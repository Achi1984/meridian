"""Bounded provider-attested market rotation and real closed-bar recovery."""
import math
import re
import time
from datetime import datetime, timedelta, timezone
from urllib.error import HTTPError
from urllib.error import URLError

from spot_discovery import BINANCE, CG, RateLimited, candles, iso, parse

OKX = "https://eea.okx.com/api/v5"
KUCOIN = "https://api.kucoin.com"
STEP = 300_000
HORIZON = 288
MAPPING_TTL = timedelta(hours=72)
MAPPING_BUDGET = 4
MAPPING_VERSION = 2
QUOTE_COIN_ID = "tether"
TIME_BUDGET = 100
PILOT_BAR_BUDGET = 1


def _base_identity(ticker, ident, now, ranked_base=None):
    fetched = parse(ticker.get("last_fetch_at"))
    return (ticker.get("coin_id") == ident and ticker.get("target_coin_id") == QUOTE_COIN_ID
            and ident != ticker.get("target_coin_id")
            and (ranked_base is None or ticker.get("base") == ranked_base)
            and ticker.get("is_stale") is False and ticker.get("is_anomaly") is False
            and fetched is not None and timedelta(0) <= now - fetched <= timedelta(hours=2))


def _market(data, markets, now, ident, ranked_base=None):
    tickers = data.get("tickers") if isinstance(data, dict) else None
    if not isinstance(tickers, list):
        raise ValueError("invalid tickers")
    for ticker in tickers:
        if not isinstance(ticker, dict):
            continue
        base = ticker.get("base")
        symbol = base + "USDT" if isinstance(base, str) else None
        if (isinstance(ticker.get("market"), dict) and ticker["market"].get("identifier") == "binance"
                and ticker.get("target") == "USDT" and symbol in markets
                and markets[symbol].get("baseAsset") == base
                and _base_identity(ticker, ident, now, ranked_base)):
            return {"exchange": "binance", "symbol": symbol, "base": base, "quote": "USDT",
                    "baseCoinId": ident, "identitySource": "coingecko-binance-ticker", "observedAt": iso(now)}
    return None


class _OKXError(Exception):
    def __init__(self, code):
        self.code = code if code in ("50011", "50040", "50061") else "other"


def _okx_data(data):
    if not isinstance(data, dict):
        raise ValueError("invalid OKX response")
    if data.get("code") != "0":
        raise _OKXError(data.get("code"))
    if not isinstance(data.get("data"), list):
        raise ValueError("invalid OKX response")
    return data["data"]


def _okx_market(data, markets, now, ident, ranked_base=None):
    tickers = data.get("tickers") if isinstance(data, dict) else None
    if not isinstance(tickers, list):
        raise ValueError("invalid tickers")
    for ticker in tickers:
        if not isinstance(ticker, dict) or not isinstance(ticker.get("market"), dict):
            continue
        base, quote = ticker.get("base"), ticker.get("target")
        if not isinstance(base, str) or quote != "USDT":
            continue
        symbol = base + "-" + quote
        spec = markets.get(symbol)
        if (ticker["market"].get("identifier") == "okex" and _base_identity(ticker, ident, now, ranked_base) and spec
                and spec.get("baseCcy") == base and spec.get("quoteCcy") == quote):
            return {"exchange": "okx", "symbol": symbol, "base": base, "quote": quote,
                    "baseCoinId": ident, "identitySource": "coingecko-okex-ticker", "observedAt": iso(now)}
    return None


def _bulk_okx(data, now):
    """Retain identity evidence for at most one 100-row CoinGecko exchange page."""
    tickers = data.get("tickers") if isinstance(data, dict) else None
    if not isinstance(tickers, list) or len(tickers) > 100:
        raise ValueError("invalid bulk ticker page")
    pairs = set()
    for ticker in tickers:
        if not isinstance(ticker, dict):
            continue
        ident, base = ticker.get("coin_id"), ticker.get("base")
        if (not isinstance(ident, str) or not re.fullmatch(r"[a-z0-9-]{1,200}", ident)
                or not isinstance(base, str) or not re.fullmatch(r"[A-Z0-9]{1,32}", base)
                or ticker.get("target") != "USDT" or not _base_identity(ticker, ident, now)
                or not isinstance(ticker.get("market"), dict) or ticker["market"].get("identifier") != "okex"):
            continue
        pairs.add((ident, base))
    return sorted(pairs)


def _kucoin_data(response):
    if not isinstance(response, dict) or response.get("code") != "200000" or not isinstance(response.get("data"), list):
        raise ValueError("invalid KuCoin response")
    return response["data"]


def _kucoin_market(data, markets, now, ident, ranked_base):
    if not isinstance(ranked_base, str):
        return None
    symbol = ranked_base + "-USDT"
    spec = markets.get(symbol)
    if not spec or spec.get("baseCurrency") != ranked_base:
        return None
    for ticker in data.get("tickers", []):
        if (isinstance(ticker, dict) and (ticker.get("market") or {}).get("identifier") == "kucoin"
                and ticker.get("target") == "USDT" and _base_identity(ticker, ident, now, ranked_base)):
            return dict(exchange="kucoin", symbol=symbol, base=ranked_base, quote="USDT",
                        baseCoinId=ident, identitySource="coingecko-kucoin-ticker", observedAt=iso(now))


def _kucoin_bar(row, end_ms):
    # KuCoin spot Klines: seconds, open, close, high, low, base volume, quote turnover.
    if not isinstance(row, list) or len(row) != 7 or not isinstance(row[0], str) or not row[0].isdigit():
        return None
    t = int(row[0]) * 1000
    return _bar([t, row[1], 0, 0, row[2], 0, t+STEP-1, row[6]], end_ms)


def _okx_bar(row, end_ms):
    try:
        if not isinstance(row, list) or len(row) < 9 or row[8] != "1":
            return None
        if not isinstance(row[0], str) or not row[0].isdigit():
            return None
        start = int(row[0])
        return _bar([start, row[1], 0, 0, row[4], 0, start + STEP - 1, row[7]], end_ms)
    except (ValueError, OverflowError):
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


def _series(client, symbol, previous, now, exchange="binance", quote="USDT"):
    end = int(now.timestamp() * 1000) // STEP * STEP
    start = end - HORIZON * STEP
    old = previous if (isinstance(previous, dict) and previous.get("symbol") == symbol
                       and previous.get("exchange", "binance") == exchange
                       and previous.get("quote", "USDT") == quote) else {}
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
        if exchange == "binance":
            rows = client.get(BINANCE, "/klines", {"symbol": symbol, "interval": "5m",
                              "startTime": missing[0][0], "endTime": end - 1, "limit": HORIZON})
            if not isinstance(rows, list):
                raise ValueError("invalid kline response")
            convert = _bar
        elif exchange == "kucoin":
            rows = _kucoin_data(client.get(KUCOIN, "/api/v1/market/candles", {
                "symbol": symbol, "type": "5min", "startAt": missing[0][0]//1000, "endAt": end//1000-1}))
            convert = _kucoin_bar
        else:
            rows = []
            after = end
            for _ in range(3):
                page = _okx_data(client.get(OKX, "/market/history-candles",
                                           {"instId": symbol, "bar": "5m", "after": str(after), "limit": "100"}))
                rows.extend(page)
                stamps = [int(r[0]) for r in page if isinstance(r, list) and r
                          and isinstance(r[0], str) and r[0].isdigit()]
                if not stamps or min(stamps) <= missing[0][0] or min(stamps) >= after:
                    break
                after = min(stamps)
            convert = _okx_bar
        received = {}
        conflicts = set()
        for row in rows:
            b = convert(row, end)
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
    result = {"symbol": symbol, "exchange": exchange, "quote": quote, "bars": bars, "watermark": watermark,
              "windowStart": start, "windowEnd": end, "windowMissing": missing,
              "truncatedStart": truncated_start, "truncatedEnd": truncated_end,
              "agedOutMissing": merged, "agedOutMissingTruncated": aged_truncated}
    wire = [[b[0], b[1], 0, 0, b[2], 0, b[0] + STEP - 1, b[3]] for b in bars]
    five, fifteen = candles(wire, now)
    provenance = {"exchange": exchange, "symbol": symbol, "quoteCurrency": quote,
                  "source": {"binance":"binance-klines", "okx":"okx-eea-history-candles",
                             "kucoin":"kucoin-spot-candles"}[exchange]}
    for interval in (five, fifteen):
        if interval:
            interval.update(provenance)
            for bar in interval["bars"]:
                bar.update({"source": provenance["source"], "quoteCurrency": quote})
    metadata = {"windowStartAt": _date(start), "windowEndAt": _date(end),
                "contiguousThrough": _date(watermark),
                "missing": [{"startAt": _date(a), "endAt": _date(b)} for a, b in missing],
                "storedBars": len(bars),
                "agedOutMissing": [{"startAt": _date(a), "endAt": _date(b)} for a, b in merged],
                "agedOutMissingTruncated": aged_truncated,
                "historyTruncated": ({"startAt": _date(truncated_start), "endAt": _date(truncated_end)}
                                     if truncated_start is not None else None)}
    return result, five, fifteen, metadata


def intervals(client, assets, state, now=None, slot_ms=None, okx_page_experiment=False):
    """Return observation map; mutate only the isolated, bounded observation state."""
    fixed_now = now
    clock = lambda: fixed_now or datetime.now(timezone.utc)
    now = clock()
    if type(slot_ms) is not int or slot_ms < 0:
        now_ms = int(now.timestamp() * 1000)
        slot_ms = now_ms - now_ms % 300_000
    deadline = time.monotonic() + TIME_BUDGET
    observations = state.setdefault("observations", {})
    diagnostics = {"sources": {name: {"requests": 0, "http": {}, "application": {}, "transport": 0,
                                     "quota": 0, "invalid": 0, "mappingMissing": 0,
                                     "freshness": 0, "warmup": 0, "eligible": 0, "observed": 0}
                               for name in ("coingecko", "binance", "okx", "kucoin")},
                   "top100": {"ranked": 0, "eligible": 0, "attempted": 0, "observed": 0},
                   "mappingCollisions": 0, "deadlineReached": False}
    observations["diagnostics"] = diagnostics

    upstream = client
    class MeasuredClient:
        def get(self, root, path, params=None):
            source = {CG: "coingecko", BINANCE: "binance", OKX: "okx", KUCOIN:"kucoin"}[root]
            stats = diagnostics["sources"][source]
            if time.monotonic() >= deadline:
                raise TimeoutError("observation deadline")
            stats["requests"] += 1
            try:
                data = upstream.get(root, path, params)
                if root == OKX:
                    _okx_data(data)
                elif path == "/exchangeInfo" and (not isinstance(data, dict) or not isinstance(data.get("symbols"), list)):
                    raise ValueError("invalid exchange info")
                elif path.endswith("/tickers") and root == CG and (
                        not isinstance(data, dict) or not isinstance(data.get("tickers"), list)):
                    raise ValueError("invalid tickers")
                return data
            except RateLimited as exc:
                stats["quota"] += 1
                code = getattr(exc, "code", None)
                if type(code) is int and 100 <= code <= 599:
                    key = str(code)
                    stats["http"][key] = stats["http"].get(key, 0) + 1
                raise
            except _OKXError as exc:
                stats["application"][exc.code] = stats["application"].get(exc.code, 0) + 1
                if exc.code != "other":
                    stats["quota"] += 1
                    raise RateLimited("provider rate limited") from exc
                stats["invalid"] += 1
                raise
            except HTTPError as exc:
                code = str(exc.code) if type(exc.code) is int and 100 <= exc.code <= 599 else "other"
                stats["http"][code] = stats["http"].get(code, 0) + 1
                if exc.code in (418, 429):
                    stats["quota"] += 1
                raise
            except (URLError, TimeoutError, OSError):
                stats["transport"] += 1
                raise
            except Exception:
                stats["invalid"] += 1
                raise

    client = MeasuredClient()
    cache = observations.get("markets")
    cache = cache if isinstance(cache, dict) else {}
    series = observations.get("series")
    series = series if isinstance(series, dict) else {}
    history = observations.get("barHistory")
    history = history if isinstance(history, dict) else {}
    history = dict(list(history.items())[-1000:])
    rows = sorted((r for r in assets if isinstance(r, dict) and isinstance(r.get("id"), str)
                   and re.fullmatch(r"[a-z0-9-]+", r["id"])
                   and type(r.get("market_cap_rank")) is int and 1 <= r["market_cap_rank"] <= 1000),
                  key=lambda r: r["market_cap_rank"])
    ranked_bases = {row["id"]: row["symbol"].upper() for row in rows
                    if isinstance(row.get("symbol"), str) and row["symbol"]}
    ids = {row["id"] for row in rows}
    # Pending detections can be enriched even if absent from the current ranked pages.
    for event in state.get("signals", []):
        if (isinstance(event, dict) and isinstance(event.get("id"), str)
                and re.fullmatch(r"[a-z0-9-]+", event["id"])
                and (not event.get("market") or not event.get("quote"))):
            ids.add(event["id"])
    ranked = {r["id"] for r in rows}
    pending = sorted(ids - ranked)
    retained_cache = [(ident, value) for ident, value in cache.items()
                      if isinstance(ident, str) and re.fullmatch(r"[a-z0-9-]+", ident)
                      and ident != QUOTE_COIN_ID and isinstance(value, dict)]
    retained_cache.sort(key=lambda item: (item[0] in ids, item[1].get("checkedAt", "")), reverse=True)
    cache = dict(retained_cache[:1100])
    top = {r["id"] for r in rows if r["market_cap_rank"] <= 100}
    pilot_rows = [r for r in rows if 101 <= r["market_cap_rank"] <= 1000]
    pilot_ids = {r["id"] for r in pilot_rows if not r.get("_ambiguousRankOrId")}
    ambiguous_pilot_ids = {r["id"] for r in pilot_rows if r.get("_ambiguousRankOrId")}
    watchlist = state.get("watchlist")
    watchlist = watchlist if isinstance(watchlist, dict) else {}
    signalled = set()
    for ident in pilot_ids:
        item = watchlist.get(ident)
        expires = parse(item.get("expiresAt")) if isinstance(item, dict) else None
        if expires and timedelta(0) <= expires - now:
            signalled.add(ident)
    for event in state.get("signals", []):
        if (not isinstance(event, dict) or not isinstance(event.get("id"), str)
                or event["id"] not in pilot_ids):
            continue
        detected = parse(event.get("detectedAt") or event.get("firstObservedAt"))
        if (event.get("type") in ("new", "reentry", "breakout") and detected
                and timedelta(0) <= now - detected <= timedelta(days=7)):
            signalled.add(event["id"])
    diagnostics["pilot101To1000"] = {
        "ranked": len(pilot_rows), "signalled": len(signalled), "verifiedMapped": 0,
        "eligible": 0, "attempted": 0, "observed": 0, "maxPerScan": PILOT_BAR_BUDGET,
        "reasons": {}, "byBand": {band: {"ranked": 0, "mapped": 0, "eligible": 0,
                                         "attempted": 0, "observed": 0, "empty": True,
                                         "reasons": {}}
                                   for band in ("top500", "top1000")},
    }
    diagnostics["top100"]["ranked"] = len(top)
    retained = []
    for ident, value in series.items():
        if not isinstance(value, dict):
            continue
        last_top = parse(value.get("lastTopAt"))
        last_pilot = parse(value.get("lastPilotAt"))
        if (ident in top or last_top and timedelta(0) <= now - last_top <= timedelta(hours=24)
                or last_pilot and timedelta(0) <= now - last_pilot <= timedelta(hours=24)):
            retained.append((ident, value))
    retained.sort(key=lambda item: (item[0] in top, item[1].get("lastTopAt", ""),
                                    item[1].get("lastPilotAt", "")), reverse=True)
    series = dict(retained[:200])
    venues = {}
    try:
        info = client.get(BINANCE, "/exchangeInfo")
        markets = {s["symbol"]: s for s in info["symbols"] if s.get("status") == "TRADING"
                   and s.get("quoteAsset") == "USDT" and s.get("isSpotTradingAllowed") is True}
        venues["binance"] = markets
    except Exception:
        pass
    try:
        specs = _okx_data(client.get(OKX, "/public/instruments", {"instType": "SPOT"}))
        venues["okx"] = {s["instId"]: s for s in specs if isinstance(s, dict)
                          and s.get("instType") == "SPOT" and s.get("state") == "live"
                          and s.get("quoteCcy") == "USDT"
                          and s.get("ruleType", "normal") == "normal" and isinstance(s.get("instId"), str)}
    except Exception:
        pass

    def verified(market, ident):
        if not isinstance(market, dict):
            return False
        venue = market.get("exchange")
        symbol = market.get("symbol")
        if not isinstance(symbol, str):
            return False
        spec = venues.get(venue, {}).get(symbol)
        observed = parse(market.get("observedAt"))
        if not spec or not observed or not timedelta(0) <= clock() - observed < MAPPING_TTL:
            return False
        if (not isinstance(market.get("base"), str) or market.get("baseCoinId") != ident
                or ident == QUOTE_COIN_ID or market["base"] != ranked_bases.get(ident, market["base"])):
            return False
        if venue == "binance":
            return (market.get("identitySource") == "coingecko-binance-ticker"
                    and market.get("quote") == "USDT" and market.get("base") == spec.get("baseAsset")
                    and symbol == market.get("base") + "USDT")
        if venue == "kucoin":
            return (ident in top and market.get("identitySource") == "coingecko-kucoin-ticker"
                    and market.get("quote") == "USDT" and market["base"] == spec.get("baseCurrency")
                    and symbol == market["base"] + "-USDT")
        return (venue == "okx" and market.get("identitySource") == "coingecko-okex-ticker"
                and market.get("quote") == "USDT" and market.get("base") == spec.get("baseCcy")
                and symbol == market.get("base") + "-USDT")

    # Supplement the Top-100 only. A matching venue ticker is merely a lookup hint;
    # every accepted market also needs a fresh CoinGecko coin-ID and quote-ID attestation.
    def has_primary(ident):
        entry = cache.get(ident, {})
        choices = entry.get("candidates") or [entry.get("market")]
        return any(isinstance(m, dict) and m.get("exchange") in ("okx","binance")
                   and verified(m, ident) for m in choices)

    if any(ident != QUOTE_COIN_ID and not has_primary(ident) for ident in top):
        try:
            specs = _kucoin_data(client.get(KUCOIN, "/api/v2/symbols"))
            catalog = {s["symbol"]: s for s in specs if isinstance(s, dict)
                       and s.get("enableTrading") is True and s.get("quoteCurrency") == "USDT"
                       and isinstance(s.get("baseCurrency"), str)
                       and s.get("symbol") == s["baseCurrency"] + "-USDT"}
            if catalog:
                venues["kucoin"] = catalog
        except Exception:
            pass

    def rotate(ordered, cursor_key, limit):
        cursor = observations.get(cursor_key, 0)
        cursor = cursor if type(cursor) is int and cursor >= 0 else 0
        attempts = scanned = 0
        limited = False
        while ordered and scanned < len(ordered) and attempts < limit and time.monotonic() < deadline:
            ident = ordered[(cursor + scanned) % len(ordered)]
            scanned += 1
            if ident == QUOTE_COIN_ID or ident in bulk_markets:
                continue
            cached = cache.get(ident, {})
            checked = parse(cached.get("checkedAt"))
            ttl = (MAPPING_TTL if cached.get("market") else
                   timedelta(minutes=5) if cached.get("retryStale") else timedelta(hours=12))
            choices = cached.get("candidates") if isinstance(cached.get("candidates"), list) else [cached.get("market")]
            checked_venues = cached.get("venues")
            kucoin_candidate = (ident in top and not has_primary(ident)
                                and ranked_bases.get(ident, "")+"-USDT" in venues.get("kucoin", {}))
            check_venues = set(venues) if kucoin_candidate else set(venues)-{"kucoin"}
            new_venue = (isinstance(checked_venues, list) and bool(check_venues - set(checked_venues))
                         or checked_venues is None and not cached.get("market") and "okx" in venues)
            migration = (cached.get("mappingVersion") != MAPPING_VERSION and "okx" in venues
                         and (checked_venues is None or not cached.get("market") or
                              isinstance(checked_venues, list) and "okx" in checked_venues or
                              any(isinstance(m, dict) and m.get("identitySource") == "coingecko-okx-ticker"
                                  for m in choices)))
            if (checked and timedelta(0) <= clock() - checked < ttl
                    and not new_venue and not migration
                    and (not cached.get("market") or any(verified(m, ident) for m in choices))):
                continue
            attempts += 1
            try:
                venue_ids = "binance,okex,kucoin" if kucoin_candidate else "binance,okex"
                data = client.get(CG, "/coins/" + ident + "/tickers",
                                  {"exchange_ids": venue_ids, "order": "volume_desc"})
                observed = clock()
                choices = []
                mappers = [("binance", _market), ("okx", _okx_market)]
                if kucoin_candidate:
                    mappers.append(("kucoin", _kucoin_market))
                for venue, mapper in mappers:
                    if venue not in venues:
                        continue
                    market = mapper(data, venues[venue], observed, ident, ranked_bases.get(ident))
                    if market:
                        choices.append(market)
                    else:
                        diagnostics["sources"][venue]["mappingMissing"] += 1
                # Recheck at the provider's original timestamp to distinguish
                # expired identity evidence from a missing or contradictory identity.
                retry_stale = not choices and any(
                    mapper({"tickers": [ticker]}, venues[venue], fetched, ident, ranked_bases.get(ident))
                    for ticker in data["tickers"] if isinstance(ticker, dict)
                    and (fetched := parse(ticker.get("last_fetch_at"))) is not None
                    and observed - fetched > timedelta(hours=2)
                    for venue, mapper in mappers if venue in venues)
                cache[ident] = {"checkedAt": iso(observed), "market": choices[0] if choices else None,
                                "candidates": choices, "venues": sorted(check_venues),
                                "mappingVersion": MAPPING_VERSION}
                if retry_stale:
                    cache[ident]["retryStale"] = True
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

    # The bulk lookup consumes one existing mapping slot. The experiment keeps
    # two independently fresh pages while sharing the same request cadence.
    legacy_bulk = observations.get("okxBulkPage")
    legacy_bulk = legacy_bulk if isinstance(legacy_bulk, dict) else {}
    if okx_page_experiment:
        saved_pages = observations.get("okxBulkPages")
        saved_pages = saved_pages if isinstance(saved_pages, dict) else {}
        pages = {}
        for page, value in saved_pages.items():
            if (page not in ("1", "2") or not isinstance(value, dict)
                    or not isinstance(value.get("pairs"), list) or len(value["pairs"]) > 100):
                continue
            pairs = [(ident, base) for pair in value["pairs"]
                     if isinstance(pair, (list, tuple)) and len(pair) == 2
                     for ident, base in [pair]
                     if isinstance(ident, str) and re.fullmatch(r"[a-z0-9-]{1,200}", ident)
                     and isinstance(base, str) and re.fullmatch(r"[A-Z0-9]{1,32}", base)]
            pages[page] = {"checkedAt": value.get("checkedAt"),
                           "observedAt": value.get("observedAt"), "pairs": pairs}
        legacy_migrated = False
        if "1" not in pages and legacy_bulk:
            pairs = legacy_bulk.get("pairs")
            pairs = pairs if isinstance(pairs, list) and len(pairs) <= 100 else []
            pairs = [(ident, base) for pair in pairs
                     if isinstance(pair, (list, tuple)) and len(pair) == 2
                     for ident, base in [pair]
                     if isinstance(ident, str) and re.fullmatch(r"[a-z0-9-]{1,200}", ident)
                     and isinstance(base, str) and re.fullmatch(r"[A-Z0-9]{1,32}", base)]
            pages["1"] = {"checkedAt": legacy_bulk.get("checkedAt"),
                          "observedAt": legacy_bulk.get("observedAt"), "pairs": pairs}
            legacy_migrated = True
        slot_checked = observations.get("okxBulkSlotAt")
        if slot_checked is None and legacy_migrated:
            slot_checked = legacy_bulk.get("checkedAt")
        checked = parse(slot_checked)
        next_page = observations.get("okxBulkNextPage", 2 if legacy_migrated else 1)
        next_page = next_page if type(next_page) is int and next_page in (1, 2) else 1
        requested_page = None
    else:
        bulk = legacy_bulk
        saved_pages = observations.pop("okxBulkPages", None)
        last_request = observations.pop("okxBulkSlotAt", None)
        observations.pop("okxBulkNextPage", None)
        if isinstance(saved_pages, dict):
            first_page = saved_pages.get("1")
            if isinstance(first_page, dict):
                bulk = dict(first_page)
            if parse(last_request) is not None:
                bulk["checkedAt"] = last_request
            observations["okxBulkPage"] = bulk
        checked = parse(bulk.get("checkedAt"))
    used_bulk = 0
    bulk_limited = False
    if (venues.get("okx") and len(ids) > MAPPING_BUDGET and
            (checked is None or not timedelta(0) <= now - checked < timedelta(minutes=30))):
        used_bulk = 1
        requested_page = next_page if okx_page_experiment else 1
        if okx_page_experiment:
            observations["okxBulkSlotAt"] = iso(now)
            page_cache = pages.setdefault(str(requested_page), {})
            page_cache["checkedAt"] = iso(now)
        else:
            bulk["checkedAt"] = iso(now)
        try:
            page = client.get(CG, "/exchanges/okex/tickers",
                              {"order": "volume_desc", "page": requested_page})
            observed = clock()
            pairs = _bulk_okx(page, observed)
            if okx_page_experiment:
                page_cache.update({"observedAt": iso(observed), "pairs": pairs})
            else:
                bulk.update({"observedAt": iso(observed), "pairs": pairs})
        except RateLimited:
            bulk_limited = True
        except HTTPError as exc:
            bulk_limited = exc.code in (418, 429)
        except (KeyError, ValueError, OSError, TimeoutError):
            pass
        if okx_page_experiment:
            observations["okxBulkNextPage"] = 3 - requested_page
            observations["okxBulkPages"] = pages
            observations.pop("okxBulkPage", None)
        else:
            observations["okxBulkPage"] = bulk
    elif okx_page_experiment:
        observations["okxBulkPages"] = pages
        if legacy_migrated:
            observations["okxBulkNextPage"] = next_page
            observations["okxBulkSlotAt"] = iso(checked) if checked else None
            observations.pop("okxBulkPage", None)
    if not okx_page_experiment:
        bulk_pages = {"1": bulk}
    else:
        bulk_pages = pages
    bulk_markets = {}
    bulk_page_markets = {"1": {}, "2": {}}
    bulk_page_pairs = {"1": set(), "2": set()}
    bulk_blocked = set()
    attested_owners = {}
    valid_page_pairs = {}
    for page_number, page_cache in bulk_pages.items():
        bulk_at = parse(page_cache.get("observedAt"))
        pairs = page_cache.get("pairs", [])
        if (bulk_at and timedelta(0) <= clock() - bulk_at < MAPPING_TTL
                and isinstance(pairs, list) and len(pairs) <= 100):
            valid_page_pairs[page_number] = (bulk_at, pairs)
    bases, owners = {}, {}
    for page_number, (_, pairs) in valid_page_pairs.items():
        for pair in pairs:
            if not isinstance(pair, (list, tuple)) or len(pair) != 2 or not all(isinstance(v, str) for v in pair):
                continue
            ident, base = pair
            if ident == QUOTE_COIN_ID or base != ranked_bases.get(ident, base):
                continue
            bases.setdefault(ident, set()).add(base)
            owners.setdefault(base, set()).add(ident)
            bulk_page_pairs[page_number].add((ident, base))
            symbol = base + "-USDT"
            attested_owners.setdefault(symbol, set()).add(ident)
    for ident, matches in bases.items():
        for base in matches:
            symbol = base + "-USDT"
            if len(matches) != 1 or len(owners[base]) != 1:
                bulk_blocked.add(symbol)
                continue
            attested_owners[symbol] = ident
            spec = venues.get("okx", {}).get(symbol)
            if ident in ids and spec and spec.get("baseCcy") == base and spec.get("quoteCcy") == "USDT":
                for page_number in valid_page_pairs:
                    if (ident, base) in bulk_page_pairs[page_number]:
                        market = {"exchange": "okx", "symbol": symbol, "base": base, "quote": "USDT",
                                  "identitySource": "coingecko-okex-bulk", "observedAt": iso(
                                      valid_page_pairs[page_number][0])}
                        bulk_page_markets[page_number].setdefault(ident, {})[symbol] = market
                page_market = next((markets.get(ident, {}).get(symbol)
                                    for markets in bulk_page_markets.values()
                                    if symbol in markets.get(ident, {})), None)
                if page_market:
                    bulk_markets.setdefault(ident, page_market)
    for symbol, symbol_owners in list(attested_owners.items()):
        if isinstance(symbol_owners, set):
            if len(symbol_owners) != 1:
                bulk_blocked.add(symbol)
                attested_owners.pop(symbol)
            else:
                attested_owners[symbol] = next(iter(symbol_owners))
    diagnostics["bulkOKX"] = {"attempted": bool(used_bulk), "mapped": len(bulk_markets),
                              "ambiguousSymbols": len(bulk_blocked)}
    if okx_page_experiment:
        diagnostics["bulkOKX"]["page"] = requested_page
        diagnostics["bulkOKX"]["freshPages"] = sorted(valid_page_pairs)
    if venues and not bulk_limited:
        pending_attempts, limited = rotate(pending, "pendingCursor", 1)
        remaining = MAPPING_BUDGET - used_bulk - pending_attempts
        if not limited:
            top_budget = min(2, remaining)
            # Prioritize one existing identity lookup only when a catalog hint can
            # recover an unmapped member; the hint itself never attests a coin ID.
            hints = [r["id"] for r in rows if r["id"] in top and not has_primary(r["id"])
                     and r["id"] not in bulk_markets and ranked_bases.get(r["id"], "")+"-USDT"
                     in venues.get("kucoin", {})]
            used, limited = rotate(hints, "topFallbackCursor", min(1, top_budget))
            remaining -= used
            if not limited:
                regular, limited = rotate([r["id"] for r in rows if r["market_cap_rank"] <= 100],
                                          "topCursor", top_budget-used)
                remaining -= regular
        if not limited:
            priority = [r["id"] for r in pilot_rows if r["id"] in signalled]
            used, limited = rotate(priority, "priorityMappingCursor", remaining)
            remaining -= used
        if not limited and remaining:
            lower_order = [r["id"] for r in pilot_rows
                           if r["id"] in pilot_ids and r["id"] not in signalled]
            used, limited = rotate(lower_order, "cursor", remaining)
            remaining -= used
        if not limited and remaining:
            rotate([r["id"] for r in rows if r["market_cap_rank"] <= 100], "topCursor", remaining)
    candidates = {}
    for ident, entry in cache.items():
        choices = entry.get("candidates") if isinstance(entry.get("candidates"), list) else [entry.get("market")]
        candidates[ident] = []
        for market in choices:
            if verified(market, ident) and all((m["exchange"], m["symbol"]) != (market["exchange"], market["symbol"])
                                        for m in candidates[ident]):
                candidates[ident].append({key: value for key, value in market.items() if key != "baseCoinId"})
        if not candidates[ident]:
            market = entry.get("market")
            if isinstance(market, dict) and market.get("exchange") in diagnostics["sources"]:
                diagnostics["sources"][market["exchange"]]["freshness"] += 1
    for ident, market in bulk_markets.items():
        choices = candidates.setdefault(ident, [])
        if not any((m["exchange"], m["symbol"]) == ("okx", market["symbol"]) for m in choices):
            choices.append(market)
    owners = {}
    for ident, choices in candidates.items():
        for market in choices:
            owners.setdefault((market["exchange"], market["symbol"]), []).append(ident)
    diagnostics["mappingCollisions"] = sum(len(matches) for matches in owners.values() if len(matches) > 1)
    candidates = {ident: [m for m in choices if len(owners[(m["exchange"], m["symbol"])]) == 1
                        and not (m["exchange"] == "okx" and (m["symbol"] in bulk_blocked
                                 or attested_owners.get(m["symbol"], ident) != ident))]
                  for ident, choices in candidates.items()}
    candidates = {ident: choices for ident, choices in candidates.items() if choices}
    for ident, choices in candidates.items():
        primary = [m for m in choices if m["exchange"] != "kucoin"]
        if primary:
            candidates[ident] = primary
    for ident in ambiguous_pilot_ids:
        candidates.pop(ident, None)
    if okx_page_experiment:
        ranks = {row["id"]: row["market_cap_rank"] for row in rows}
        existing_mappings = {ident for ident, entry in cache.items()
                             if any(verified(m, ident) for m in (
                                 entry.get("candidates") if isinstance(entry.get("candidates"), list)
                                 else [entry.get("market")]))}
        page1_ids = set(bulk_page_markets["1"])
        page2_verified_ids = {
            ident for ident, page_markets in bulk_page_markets["2"].items()
            if any(market["symbol"] in page_markets for market in candidates.get(ident, []))}
        incremental_ids = page2_verified_ids - page1_ids - existing_mappings
        by_band = {}
        for band, lower, upper in (("top500", 101, 500), ("top1000", 501, 1000)):
            by_band[band] = {
                "page2Verified": sum(lower <= ranks.get(ident, 0) <= upper
                                     for ident in page2_verified_ids),
                "incrementalVerified": sum(lower <= ranks.get(ident, 0) <= upper
                                           for ident in incremental_ids),
            }
        diagnostics["okxPageExperiment"] = {
            "incrementalVerifiedByBand": by_band,
            "page2Verified": len(page2_verified_ids),
            "incrementalVerified": len(incremental_ids),
        }
    quotes = {}
    if any(m["exchange"] == "binance" for choices in candidates.values() for m in choices) and time.monotonic() < deadline:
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
                            quotes[("binance", item["symbol"])] = (price, quote_at)
                    except (TypeError, ValueError, OverflowError):
                        continue
        except Exception:
            pass
    if any(m["exchange"] == "okx" for choices in candidates.values() for m in choices) and time.monotonic() < deadline:
        try:
            data = _okx_data(client.get(OKX, "/market/tickers", {"instType": "SPOT"}))
            quote_at = clock()
            for item in data:
                if not isinstance(item, dict):
                    continue
                try:
                    price = float(item.get("last"))
                    stamp = int(item.get("ts"))
                    age = int(quote_at.timestamp() * 1000) - stamp
                    if (math.isfinite(price) and price > 0 and isinstance(item.get("instId"), str)
                            and 0 <= age <= 600_000):
                        quotes[("okx", item["instId"])] = (price, datetime.fromtimestamp(stamp / 1000, timezone.utc))
                    else:
                        diagnostics["sources"]["okx"]["freshness"] += 1
                except (TypeError, ValueError, OverflowError):
                    continue
        except Exception:
            pass
    results = {}
    failures = {"binance": 0, "okx": 0, "kucoin": 0}
    rate_limited_venues = set()
    valid_ids = sorted(candidates)
    bar_cursor = observations.get("barCursor", 0)
    bar_cursor = bar_cursor if type(bar_cursor) is int and bar_cursor >= 0 else 0
    if valid_ids:
        bar_cursor %= len(valid_ids)
        valid_ids = valid_ids[bar_cursor:] + valid_ids[:bar_cursor]
        observations["barCursor"] = (bar_cursor + 1) % len(valid_ids)
    bar_positions = {ident: position for position, ident in enumerate(valid_ids)}
    # Oldest attempt first, including assets without intervals. Use the existing
    # rotating order for ties; one failed market cannot monopolize the deadline.
    last_attempt = observations.get("barAttempts")
    last_attempt = last_attempt if isinstance(last_attempt, dict) else {}
    last_attempt = {i: t for i, t in last_attempt.items() if i in top and isinstance(t, str)}
    observations["barAttempts"] = last_attempt
    valid_ids.sort(key=lambda i: last_attempt.get(i, ""))
    pilot_ranks = {r["id"]: r["market_cap_rank"] for r in pilot_rows}
    pilot_source = sorted(signalled if signalled else pilot_ids, key=pilot_ranks.get)
    pilot_mapped = [ident for ident in pilot_source if ident in candidates]
    band_ids = {
        "top500": [r["id"] for r in pilot_rows if r["market_cap_rank"] <= 500],
        "top1000": [r["id"] for r in pilot_rows if r["market_cap_rank"] > 500],
    }
    mapped_by_band = {band: [ident for ident in ids if ident in candidates]
                      for band, ids in band_ids.items()}
    eligible_by_band = {band: [ident for ident in mapped_by_band[band]
                               if not signalled or ident in signalled]
                        for band in band_ids}
    for band in band_ids:
        diagnostics["pilot101To1000"]["byBand"][band].update({
            "ranked": len(band_ids[band]), "mapped": len(mapped_by_band[band]),
            "eligible": len(eligible_by_band[band]), "empty": not band_ids[band]})
    diagnostics["pilot101To1000"]["verifiedMapped"] = sum(map(len, mapped_by_band.values()))
    diagnostics["pilot101To1000"]["eligible"] = len(pilot_mapped)
    previous_pilot_slot = observations.get("pilotAttemptSlotMs")
    already_attempted_this_slot = type(previous_pilot_slot) is int and previous_pilot_slot == slot_ms
    pilot_selected = None
    pilot_selected_band = None
    pilot_selected_index = None
    available_bands = [band for band in ("top500", "top1000") if mapped_by_band[band]]
    if not already_attempted_this_slot and pilot_mapped:
        if signalled:
            pilot_cursor = observations.get("pilotCursor", 0)
            pilot_cursor = pilot_cursor if type(pilot_cursor) is int and pilot_cursor >= 0 else 0
            pilot_selected_index = pilot_cursor % len(pilot_mapped)
            pilot_selected = pilot_mapped[pilot_selected_index]
            observations["pilotCursor"] = (pilot_selected_index + 1) % len(pilot_mapped)
        else:
            next_band = observations.get("pilotBandNext", "top500")
            if next_band not in ("top500", "top1000"):
                next_band = "top500"
            pilot_selected_band = next((band for band in (next_band, "top1000" if next_band == "top500" else "top500")
                                        if mapped_by_band[band]), None)
            if pilot_selected_band is not None:
                cursors = observations.get("pilotBandCursors")
                cursors = cursors if isinstance(cursors, dict) else {}
                pilot_selected_index = cursors.get(pilot_selected_band, 0)
                if type(pilot_selected_index) is not int or pilot_selected_index < 0:
                    pilot_selected_index = 0
                pilot_selected_index %= len(mapped_by_band[pilot_selected_band])
                pilot_selected = mapped_by_band[pilot_selected_band][pilot_selected_index]
    if pilot_selected is not None:
        pilot_selected_band = ("top500" if pilot_ranks[pilot_selected] <= 500 else "top1000")
    ordered_ids = [ident for ident in valid_ids if ident in top]
    if pilot_selected is not None:
        ordered_ids.append(pilot_selected)
    for ident, choices in candidates.items():
        results[ident] = {"market": choices[0], "fiveMinute": None, "fifteenMinute": None,
                          "observedAt": None, "status": "unavailable",
                          "reason": "candles_not_collected"}
    pilot_attempted = pilot_observed = 0
    top_attempted = set()
    for ident in ordered_ids:
        original = series.get(ident) or history.get(ident)
        choices = candidates[ident]
        if isinstance(original, dict):
            previous_key = (original.get("exchange", "binance"), original.get("symbol"),
                            original.get("quote", "USDT"))
            choices = sorted(choices, key=lambda m: (m["exchange"], m["symbol"], m["quote"]) != previous_key)
        market = choices[0]
        source = market["exchange"]
        if ident in top:
            diagnostics["top100"]["eligible"] += 1
            for venue in {m["exchange"] for m in candidates[ident]}:
                diagnostics["sources"][venue]["eligible"] += 1
        result = {"market": market, "fiveMinute": None, "fifteenMinute": None,
                  "observedAt": None, "status": "unavailable", "reason": "candles_not_collected"}
        selected = None
        selected_quality = -1
        for market in choices if ident in top else choices[:1]:
            source = market["exchange"]
            if time.monotonic() >= deadline:
                if ident == pilot_selected:
                    result["reason"] = "observation_deadline"
                continue
            if failures[source] >= 3:
                if ident == pilot_selected:
                    result["reason"] = ("rate_limited" if source in rate_limited_venues
                                        else "provider_unavailable")
                continue
            if ident in top:
                observations["barCursor"] = (bar_cursor + bar_positions[ident] + 1) % len(valid_ids)
            try:
                candle_at = clock()
                if ident in top:
                    last_attempt[ident] = iso(candle_at)
                    if ident not in top_attempted:
                        top_attempted.add(ident)
                        diagnostics["top100"]["attempted"] += 1
                else:
                    pilot_attempted += 1
                    observations["pilotAttemptSlotMs"] = slot_ms
                    observations["pilotAttemptBand"] = pilot_selected_band
                    observations["pilotAttemptId"] = ident
                saved, five, fifteen, meta = _series(client, market["symbol"], original, candle_at,
                                                     source, market["quote"])
                if ident in top:
                    saved["lastTopAt"] = iso(candle_at)
                else:
                    saved["lastPilotAt"] = iso(candle_at)
                quality = 2 if five and fifteen else 1 if five else 0
                if quality > selected_quality:
                    selected_quality = quality
                    selected = saved
                    result.update({"market": market, "fiveMinute": five, "fifteenMinute": fifteen,
                                   "barCoverage": meta, "observedAt": iso(clock()),
                                   "status": "available" if quality == 2 else "partial" if quality == 1
                                   else "unavailable",
                                   "reason": None if quality == 2 else "missing_or_stale_bars"})
                if five and fifteen:
                    if ident in top:
                        diagnostics["top100"]["observed"] += 1
                        diagnostics["sources"][source]["observed"] += 1
                    else:
                        pilot_observed += 1
                elif not five and saved["bars"]:
                    diagnostics["sources"][source]["freshness"] += 1
                else:
                    diagnostics["sources"][source]["warmup"] += 1
                failures[source] = 0
                if five and fifteen:
                    break
            except RateLimited:
                rate_limited_venues.add(source)
                failures[source] = 3
                if selected is None:
                    result["reason"] = "rate_limited"
            except HTTPError as exc:
                if exc.code in (418, 429):
                    rate_limited_venues.add(source)
                    failures[source] = 3
                else:
                    failures[source] += 1
                if selected is None:
                    result["reason"] = ("rate_limited" if source in rate_limited_venues
                                        else "provider_unavailable")
            except Exception:
                failures[source] += 1
                if selected is None:
                    result["reason"] = "provider_unavailable"
        if selected is not None:
            series[ident] = selected
            history.pop(ident, None)
            history[ident] = {key: value for key, value in selected.items() if key != "bars"}
            while len(history) > 1000:
                del history[next(iter(history))]
        results[ident] = result
    for row in pilot_rows:
        ident = row["id"]
        if ident not in results:
            results[ident] = {"market": None, "fiveMinute": None, "fifteenMinute": None,
                              "observedAt": None, "status": "unavailable",
                              "reason": "ambiguous_rank_or_id" if row.get("_ambiguousRankOrId")
                              else "no_verified_market"}
        elif row.get("_ambiguousRankOrId"):
            results[ident].update({"market": None, "reason": "ambiguous_rank_or_id"})
    if pilot_selected is not None:
        band = pilot_selected_band
        if pilot_attempted and not signalled:
            observations["pilotBandCursors"] = observations.get("pilotBandCursors", {})
            if not isinstance(observations["pilotBandCursors"], dict):
                observations["pilotBandCursors"] = {}
            observations["pilotBandCursors"][band] = (pilot_selected_index + 1) % len(mapped_by_band[band])
            observations["pilotBandNext"] = ({"top500": "top1000", "top1000": "top500"}[band]
                                             if len(available_bands) > 1 else band)
        diagnostics["pilot101To1000"]["byBand"][band]["attempted"] = pilot_attempted
        diagnostics["pilot101To1000"]["byBand"][band]["observed"] = pilot_observed
    diagnostics["pilot101To1000"]["attempted"] = pilot_attempted
    diagnostics["pilot101To1000"]["observed"] = pilot_observed
    for row in pilot_rows:
        value = results.get(row["id"], {})
        band = "top500" if row["market_cap_rank"] <= 500 else "top1000"
        ident = row["id"]
        if value.get("fiveMinute") and value.get("fifteenMinute"):
            reason = "observed"
        elif row.get("_ambiguousRankOrId"):
            reason = "ambiguous_rank_or_id"
        elif ident not in candidates:
            reason = "no_verified_market"
        elif already_attempted_this_slot and ident == observations.get("pilotAttemptId"):
            reason = "already_attempted_this_slot"
        elif signalled and ident not in signalled:
            reason = "watch_priority"
        elif not signalled and pilot_selected_band and band != pilot_selected_band:
            reason = "band_rotation"
        elif ident != pilot_selected:
            reason = "pilot_capacity"
        else:
            reason = value.get("reason") or "pilot_capacity"
        if reason != "observed":
            value["reason"] = reason
        if reason:
            reasons = diagnostics["pilot101To1000"]["reasons"]
            reasons[reason] = reasons.get(reason, 0) + 1
            band_reasons = diagnostics["pilot101To1000"]["byBand"][band]["reasons"]
            band_reasons[reason] = band_reasons.get(reason, 0) + 1
    for result in results.values():
        market = result.get("market")
        if not isinstance(market, dict):
            continue
        source = market["exchange"]
        quote_value = quotes.get((source, market["symbol"]))
        if quote_value:
            result["quote"] = {"price": quote_value[0], "currency": market["quote"],
                               "observedAt": iso(quote_value[1]),
                               "source": "binance-ticker-price" if source == "binance" else "okx-eea-tickers"}
    cache_items = list(cache.items())
    cache_items.sort(key=lambda item: (item[0] in ranked, item[0] in ids, item[1].get("checkedAt", "")), reverse=True)
    series_items = list(series.items())
    series_items.sort(key=lambda item: (item[0] in top, item[1].get("lastTopAt", ""),
                                        item[1].get("lastPilotAt", "")), reverse=True)
    observations.update({"markets": dict(cache_items[:1100]), "series": dict(series_items[:200]),
                         "barHistory": history})
    diagnostics["deadlineReached"] = time.monotonic() >= deadline
    return results
