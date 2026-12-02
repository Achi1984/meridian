"""Bounded provider-attested market rotation and real closed-bar recovery."""
import math
import re
import time
from datetime import datetime, timedelta, timezone
from urllib.error import HTTPError

from spot_discovery import BINANCE, CG, RateLimited, candles, iso, parse

STEP = 300_000
HORIZON = 288
MAPPING_TTL = timedelta(hours=72)
MAPPING_BUDGET = 4
TIME_BUDGET = 100


def _market(data, markets, now):
    tickers = data.get("tickers") if isinstance(data, dict) else None
    if not isinstance(tickers, list):
        raise ValueError("invalid tickers")
    for ticker in tickers:
        if not isinstance(ticker, dict):
            continue
        base = ticker.get("base")
        symbol = base + "USDT" if isinstance(base, str) else None
        if (ticker.get("market", {}).get("identifier") == "binance"
                and ticker.get("target") == "USDT" and symbol in markets
                and markets[symbol].get("baseAsset") == base
                and ticker.get("is_stale") is False and ticker.get("is_anomaly") is False):
            return {"exchange": "binance", "symbol": symbol, "base": base, "quote": "USDT",
                    "identitySource": "coingecko-binance-ticker", "observedAt": iso(now)}
    return None


def _bar(row, end_ms):
    try:
        if type(row[0]) is not int or type(row[6]) is not int:
            return None
        start, end = row[0], row[6]
        values = [float(row[i]) for i in (1, 4, 7)]
        if (start < 0 or start % STEP or end != start + STEP - 1 or end >= end_ms
                or not all(math.isfinite(v) and v >= 0 for v in values)
                or not values[0] or not values[1]):
            return None
        return [start, *values]
    except (TypeError, ValueError, IndexError, OverflowError):
        return None


def _missing(bars, start, end):
    present = {b[0] for b in bars}
    ranges = []
    for stamp in range(start, end, STEP):
        if stamp not in present:
            if ranges and ranges[-1][1] == stamp:
                ranges[-1][1] += STEP
            else:
                ranges.append([stamp, stamp + STEP])
    return ranges


def _date(ms):
    return iso(datetime.fromtimestamp(ms / 1000, timezone.utc))


def _series(client, symbol, previous, now):
    end = int(now.timestamp() * 1000) // STEP * STEP
    start = end - HORIZON * STEP
    old = previous if isinstance(previous, dict) and previous.get("symbol") == symbol else {}
    old_watermark = old.get("watermark")
    if type(old_watermark) is not int or old_watermark % STEP or old_watermark > end:
        old_watermark = start
    truncated_start = old.get("truncatedStart")
    truncated_end = old.get("truncatedEnd")
    if type(truncated_start) is not int or type(truncated_end) is not int:
        truncated_start = truncated_end = None
    aged_history = old.get("agedOutMissing")
    aged_history = [g for g in aged_history if isinstance(g, list) and len(g) == 2
                    and type(g[0]) is int and type(g[1]) is int and g[0] < g[1]] if isinstance(aged_history, list) else []
    aged_truncated = old.get("agedOutMissingTruncated") is True
    old_start, old_end = old.get("windowStart"), old.get("windowEnd")
    old_missing = old.get("windowMissing")
    aged = []
    if type(old_start) is int and type(old_end) is int and isinstance(old_missing, list):
        for gap in old_missing:
            if (isinstance(gap, list) and len(gap) == 2 and
                    type(gap[0]) is int and type(gap[1]) is int):
                a, b = max(old_start, gap[0]), min(start, old_end, gap[1])
                if a < b:
                    aged.append((a, b))
        if old_end < start:
            aged.append((old_end, start))
    elif old_watermark < start:
        # Older state lacks a window gap summary; the lost range is unknown.
        aged.append((old_watermark, start))
    for a, b in aged:
        truncated_start = min(truncated_start, a) if truncated_start is not None else a
        truncated_end = max(truncated_end, b) if truncated_end is not None else b
        aged_history.append([a, b])
    merged = []
    for a, b in sorted(aged_history):
        if merged and a <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    if len(merged) > 32:
        aged_truncated = True
        merged = merged[-32:]
    existing = {}
    for b in old.get("bars", []):
        if (isinstance(b, list) and len(b) == 4 and type(b[0]) is int and start <= b[0] < end
                and b[0] % STEP == 0 and all(type(v) in (int, float) and math.isfinite(v) and v >= 0 for v in b[1:])
                and b[1] > 0 and b[2] > 0):
            existing[b[0]] = b
    missing = _missing(list(existing.values()), start, end)
    if missing:
        rows = client.get(BINANCE, "/klines", {"symbol": symbol, "interval": "5m",
                          "startTime": missing[0][0], "endTime": end - 1, "limit": HORIZON})
        if not isinstance(rows, list):
            raise ValueError("invalid kline response")
        received = {}
        conflicts = set()
        for row in rows:
            b = _bar(row, end)
            if b is None or not start <= b[0] < end:
                continue
            if b[0] in received and received[b[0]] != b or b[0] in existing and existing[b[0]] != b:
                conflicts.add(b[0])
            else:
                received[b[0]] = b
        for stamp in conflicts:
            existing.pop(stamp, None)
            received.pop(stamp, None)
        existing.update(received)
    bars = sorted(existing.values())
    missing = _missing(bars, start, end)
    # Never advance a watermark past history that fell outside the retained horizon.
    watermark = old_watermark
    if missing and missing[0][0] < watermark:
        watermark = missing[0][0]
    present = {b[0] for b in bars}
    while watermark >= start and watermark < end and watermark in present:
        watermark += STEP
    result = {"symbol": symbol, "bars": bars, "watermark": watermark,
              "windowStart": start, "windowEnd": end, "windowMissing": missing,
              "truncatedStart": truncated_start, "truncatedEnd": truncated_end,
              "agedOutMissing": merged, "agedOutMissingTruncated": aged_truncated}
    wire = [[b[0], b[1], 0, 0, b[2], 0, b[0] + STEP - 1, b[3]] for b in bars]
    five, fifteen = candles(wire, now)
    metadata = {"windowStartAt": _date(start), "windowEndAt": _date(end),
                "contiguousThrough": _date(watermark),
                "missing": [{"startAt": _date(a), "endAt": _date(b)} for a, b in missing],
                "storedBars": len(bars),
                "agedOutMissing": [{"startAt": _date(a), "endAt": _date(b)} for a, b in merged],
                "agedOutMissingTruncated": aged_truncated,
                "historyTruncated": ({"startAt": _date(truncated_start), "endAt": _date(truncated_end)}
                                     if truncated_start is not None else None)}
    return result, five, fifteen, metadata


def intervals(client, assets, state, now=None):
    """Return observation map; mutate only the isolated, bounded observation state."""
    fixed_now = now
    clock = lambda: fixed_now or datetime.now(timezone.utc)
    now = clock()
    deadline = time.monotonic() + TIME_BUDGET
    observations = state.setdefault("observations", {})
    cache = observations.get("markets")
    cache = cache if isinstance(cache, dict) else {}
    series = observations.get("series")
    series = series if isinstance(series, dict) else {}
    history = observations.get("barHistory")
    history = history if isinstance(history, dict) else {}
    history = dict(list(history.items())[-1000:])
    rows = sorted((r for r in assets if isinstance(r.get("id"), str)
                   and type(r.get("market_cap_rank")) is int),
                  key=lambda r: r["market_cap_rank"])
    ids = {row["id"] for row in rows}
    # Pending detections can be enriched even if absent from the current ranked pages.
    for event in state.get("signals", []):
        if (isinstance(event, dict) and isinstance(event.get("id"), str)
                and re.fullmatch(r"[a-z0-9-]+", event["id"])
                and (not event.get("market") or not event.get("quote"))):
            ids.add(event["id"])
    ranked = {r["id"] for r in rows[:1000]}
    pending = sorted(ids - ranked)
    retained_cache = [(ident, value) for ident, value in cache.items()
                      if isinstance(ident, str) and re.fullmatch(r"[a-z0-9-]+", ident)
                      and isinstance(value, dict)]
    retained_cache.sort(key=lambda item: (item[0] in ids, item[1].get("checkedAt", "")), reverse=True)
    cache = dict(retained_cache[:1100])
    top = {r["id"] for r in rows if r["market_cap_rank"] <= 100}
    retained = []
    for ident, value in series.items():
        if not isinstance(value, dict):
            continue
        last_top = parse(value.get("lastTopAt"))
        if ident in top or last_top and timedelta(0) <= now - last_top <= timedelta(hours=24):
            retained.append((ident, value))
    retained.sort(key=lambda item: (item[0] in top, item[1].get("lastTopAt", "")), reverse=True)
    series = dict(retained[:200])
    try:
        info = client.get(BINANCE, "/exchangeInfo")
        markets = {s["symbol"]: s for s in info["symbols"] if s.get("status") == "TRADING"
                   and s.get("quoteAsset") == "USDT" and s.get("isSpotTradingAllowed") is True}
    except Exception:
        cache_items = list(cache.items())
        cache_items.sort(key=lambda item: (item[0] in ids, item[1].get("checkedAt", "")), reverse=True)
        series_items = list(series.items())
        series_items.sort(key=lambda item: (item[0] in top, item[1].get("lastTopAt", "")), reverse=True)
        observations.update({"markets": dict(cache_items[:1100]), "series": dict(series_items[:200]),
                             "barHistory": history})
        return {}

    def rotate(ordered, cursor_key, limit):
        cursor = observations.get(cursor_key, 0)
        cursor = cursor if type(cursor) is int and cursor >= 0 else 0
        attempts = scanned = 0
        limited = False
        while ordered and scanned < len(ordered) and attempts < limit and time.monotonic() < deadline:
            ident = ordered[(cursor + scanned) % len(ordered)]
            scanned += 1
            cached = cache.get(ident, {})
            checked = parse(cached.get("checkedAt"))
            ttl = MAPPING_TTL if cached.get("market") else timedelta(hours=12)
            if checked and timedelta(0) <= now - checked < ttl:
                continue
            attempts += 1
            try:
                data = client.get(CG, "/coins/" + ident + "/tickers",
                                  {"exchange_ids": "binance", "order": "volume_desc"})
                observed = clock()
                market = _market(data, markets, observed)
                cache[ident] = {"checkedAt": iso(observed), "market": market}
            except RateLimited:
                limited = True
                break
            except HTTPError as exc:
                if exc.code in (418, 429):
                    limited = True
                    break
            except Exception:
                continue
        if ordered:
            observations[cursor_key] = (cursor + scanned) % len(ordered)
        return attempts, limited

    pending_attempts, limited = rotate(pending, "pendingCursor", 1)
    if not limited:
        rotate([r["id"] for r in rows[:1000]], "cursor", MAPPING_BUDGET - pending_attempts)
    valid = {}
    for ident, entry in cache.items():
        market = entry.get("market")
        verified = parse(market.get("observedAt")) if isinstance(market, dict) else None
        symbol = market.get("symbol") if isinstance(market, dict) else None
        if (verified and timedelta(0) <= clock() - verified < MAPPING_TTL and symbol in markets
                and market.get("base") == markets[symbol].get("baseAsset")
                and market.get("quote") == "USDT"):
            valid[ident] = market
    owners = {}
    for ident, market in valid.items():
        owners.setdefault(market["symbol"], []).append(ident)
    valid = {ident: market for ident, market in valid.items() if len(owners[market["symbol"]]) == 1}
    quotes = {}
    quote_at = None
    if valid and time.monotonic() < deadline:
        try:
            data = client.get(BINANCE, "/ticker/price")
            quote_at = clock()
            if isinstance(data, list):
                for item in data:
                    if not isinstance(item, dict):
                        continue
                    try:
                        price = float(item.get("price"))
                        if math.isfinite(price) and price > 0 and isinstance(item.get("symbol"), str):
                            quotes[item["symbol"]] = price
                    except (TypeError, ValueError, OverflowError):
                        continue
        except Exception:
            pass
    results = {}
    failures = 0
    valid_ids = sorted(valid)
    bar_cursor = observations.get("barCursor", 0)
    bar_cursor = bar_cursor if type(bar_cursor) is int and bar_cursor >= 0 else 0
    if valid_ids:
        bar_cursor %= len(valid_ids)
        valid_ids = valid_ids[bar_cursor:] + valid_ids[:bar_cursor]
        observations["barCursor"] = (bar_cursor + 1) % len(valid_ids)
    for position, ident in enumerate(valid_ids):
        market = valid[ident]
        result = {"market": market, "fiveMinute": None, "fifteenMinute": None,
                  "observedAt": None, "status": "unavailable", "reason": "candles_not_collected"}
        if market["symbol"] in quotes:
            result["quote"] = {"price": quotes[market["symbol"]], "currency": "USDT",
                               "observedAt": iso(quote_at), "source": "binance-ticker-price"}
        if ident in top and time.monotonic() < deadline and failures < 3:
            observations["barCursor"] = (bar_cursor + position + 1) % len(valid_ids)
            try:
                candle_at = clock()
                previous = series.get(ident) or history.get(ident)
                saved, five, fifteen, meta = _series(client, market["symbol"], previous, candle_at)
                saved["lastTopAt"] = iso(candle_at)
                series[ident] = saved
                history.pop(ident, None)
                history[ident] = {key: value for key, value in saved.items() if key != "bars"}
                while len(history) > 1000:
                    del history[next(iter(history))]
                result.update({"fiveMinute": five, "fifteenMinute": fifteen, "barCoverage": meta,
                               "observedAt": iso(clock()), "status": "available" if five and fifteen
                               else "partial" if five else "unavailable"})
                result["reason"] = None if five and fifteen else "missing_or_stale_bars"
                failures = 0
            except RateLimited:
                failures = 3
                result["reason"] = "rate_limited"
            except HTTPError as exc:
                failures = 3 if exc.code in (418, 429) else failures + 1
                result["reason"] = "provider_unavailable"
            except Exception:
                failures += 1
                result["reason"] = "provider_unavailable"
        results[ident] = result
    cache_items = list(cache.items())
    cache_items.sort(key=lambda item: (item[0] in ranked, item[0] in ids, item[1].get("checkedAt", "")), reverse=True)
    series_items = list(series.items())
    series_items.sort(key=lambda item: (item[0] in top, item[1].get("lastTopAt", "")), reverse=True)
    observations.update({"markets": dict(cache_items[:1100]), "series": dict(series_items[:200]),
                         "barHistory": history})
    return results
