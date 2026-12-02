"""Read-only, cross-chain ranked discovery; no order or execution endpoints."""
import json
import math
import re
import time
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode
from urllib.error import HTTPError
from urllib.request import Request, urlopen

CG = "https://api.coingecko.com/api/v3"
BINANCE = "https://api.binance.com/api/v3"
PAGE_SIZE = 250
PAGES = 4
FRESH_SECONDS = 1800


def iso(dt):
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def parse(value):
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return dt.astimezone(timezone.utc) if dt.tzinfo else None
    except (AttributeError, ValueError, OverflowError):
        return None


def number(value):
    return value if type(value) in (int, float) and math.isfinite(value) and value >= 0 else None


class Client:
    def __init__(self):
        self.last = {}
        self.blocked = set()

    def get(self, root, path, params=None):
        # Per-provider minimum spacing, including failed requests. No retries on 429.
        if root in self.blocked:
            raise RateLimited("provider rate limited")
        delay = 5.0 if root == CG else 0.25
        time.sleep(max(0, self.last.get(root, 0) + delay - time.monotonic()))
        self.last[root] = time.monotonic()
        url = root + path + ("?" + urlencode(params) if params else "")
        try:
            with urlopen(Request(url, headers={"User-Agent": "Meridian-discovery/1", "Accept": "application/json"}), timeout=15) as response:
                return json.load(response)
        except HTTPError as exc:
            if exc.code in (418, 429):
                self.blocked.add(root)
                raise RateLimited("provider rate limited") from exc
            raise


class RateLimited(Exception):
    pass


def candles(rows, now):
    """Return real closed, contiguous Binance 5m candles; never fabricate bars."""
    try:
        bars = []
        for row in rows:
            start, end = int(row[0]), int(row[6])
            opening, close, volume = number(float(row[1])), number(float(row[4])), number(float(row[7]))
            if start % 300000 or end != start + 299999 or not opening or not close or volume is None:
                return None, None
            if end < int(now.timestamp() * 1000):
                bars.append((start, end, opening, close, volume))
        bars.sort()
        if len({bar[0] for bar in bars}) != len(bars):
            return None, None
        last = bars[-1]
        if int(now.timestamp() * 1000) - last[1] > 600000:
            return None, None
        def result(group):
            return {"startAt": iso(datetime.fromtimestamp(group[0][0]/1000, timezone.utc)),
                    "endAt": iso(datetime.fromtimestamp((group[-1][1]+1)/1000, timezone.utc)),
                    "openQuote": group[0][2], "closeQuote": group[-1][3],
                    "volumeQuote": sum(bar[4] for bar in group),
                    "bars": [{"startAt": iso(datetime.fromtimestamp(b[0]/1000, timezone.utc)),
                              "endAt": iso(datetime.fromtimestamp((b[1]+1)/1000, timezone.utc)),
                              "openQuote": b[2], "closeQuote": b[3], "volumeQuote": b[4]} for b in group]}
        five = result([last])
        group = bars[-3:]
        fifteen = result(group) if len(group) == 3 and all(
            group[i+1][0] - group[i][0] == 300000 and group[i][1] == group[i][0] + 299999
            for i in range(2)) and group[-1][1] == group[-1][0] + 299999 else None
        return five, fifteen
    except (ValueError, TypeError, IndexError, OverflowError):
        return None, None


def collect(client, now=None):
    pages, assets, ids, ranks, duplicates, stale = [], [], set(), set(), [], []
    limited = False
    for page in range(1, PAGES + 1):
        detail = {"page": page, "status": "ok", "count": 0, "error": None, "observedAt": None}
        try:
            if limited:
                raise ValueError("provider rate limited")
            rows = client.get(CG, "/coins/markets", {"vs_currency": "usd", "order": "market_cap_desc",
                              "per_page": PAGE_SIZE, "page": page, "sparkline": "false"})
            sampled_at = now or datetime.now(timezone.utc)
            detail["observedAt"] = iso(sampled_at)
            if not isinstance(rows, list) or len(rows) != PAGE_SIZE:
                raise ValueError("unexpected page length")
            detail["count"] = len(rows)
            for row in rows:
                ident, rank = row.get("id"), row.get("market_cap_rank")
                if not isinstance(ident, str) or not re.fullmatch(r"[a-z0-9-]+", ident) or type(rank) is not int or not 1 <= rank <= 1000:
                    detail["status"] = "stale"
                    continue
                if ident in ids or rank in ranks:
                    duplicates.append(ident)
                    detail["status"] = "stale"
                    continue
                ids.add(ident)
                ranks.add(rank)
                updated = parse(row.get("last_updated"))
                if updated is None or not 0 <= (sampled_at - updated).total_seconds() <= FRESH_SECONDS:
                    stale.append(ident)
                    detail["status"] = "stale"
                assets.append({**row, "_page": page, "_pageObservedAt": iso(sampled_at)})
        except Exception as exc:
            detail["status"] = "failed"
            if isinstance(exc, RateLimited) or isinstance(exc, HTTPError) and exc.code in (418, 429):
                limited = True
            detail["error"] = "rate_limited" if limited else type(exc).__name__
        pages.append(detail)
    complete = len(ids) == 1000 and ranks == set(range(1, 1001)) and all(p["status"] == "ok" for p in pages)
    symbols = {}
    for row in assets:
        if isinstance(row.get("symbol"), str):
            symbols.setdefault(row["symbol"].lower(), []).append(row["id"])
    coverage = {"status": "complete" if complete else ("partial" if assets else "unavailable"),
                "pages": pages, "uniqueAssets": len(ids), "duplicateIds": duplicates,
                "duplicateSymbols": {key: value for key, value in symbols.items() if len(value) > 1},
                "staleAssets": stale, "listings": "unavailable", "wrapperIdentity": "unverified",
                "capabilities": {"continuousIntervals": "unavailable", "markets101To1000": "unavailable",
                                 "liquidity": "unavailable"}}
    return assets, coverage


def intervals(client, assets, now=None):
    """Resolve canonical ID through CoinGecko's Binance ticker before using candles."""
    results = {}
    try:
        info = client.get(BINANCE, "/exchangeInfo")
        markets = {s["symbol"]: s for s in info["symbols"] if s.get("status") == "TRADING"
                   and s.get("quoteAsset") == "USDT" and s.get("isSpotTradingAllowed") is True}
    except Exception:
        return results
    for row in sorted(assets, key=lambda a: a["market_cap_rank"]):
        if row["market_cap_rank"] > 100:
            continue
        ident = row["id"]
        try:
            data = client.get(CG, "/coins/" + ident + "/tickers", {"exchange_ids": "binance", "order": "volume_desc"})
            market_at = now or datetime.now(timezone.utc)
            matches = [t for t in data["tickers"] if t.get("market", {}).get("identifier") == "binance"
                       and t.get("target") == "USDT" and isinstance(t.get("base"), str)
                       and t["base"] + "USDT" in markets
                       and markets[t["base"] + "USDT"].get("baseAsset") == t["base"]
                       and t.get("is_stale") is False and t.get("is_anomaly") is False]
            if not matches:
                continue
            symbol = matches[0]["base"] + "USDT"
            bars = client.get(BINANCE, "/klines", {"symbol": symbol, "interval": "5m", "limit": 4})
            candle_at = now or datetime.now(timezone.utc)
            five, fifteen = candles(bars, candle_at)
            results[ident] = {"market": {"exchange": "binance", "symbol": symbol, "base": matches[0]["base"], "quote": "USDT",
                                          "identitySource": "coingecko-binance-ticker", "observedAt": iso(market_at)},
                              "fiveMinute": five, "fifteenMinute": fifteen,
                              "observedAt": iso(candle_at), "status": "available" if five and fifteen else "partial" if five else "unavailable"}
        except RateLimited:
            break
        except HTTPError as exc:
            if exc.code in (418, 429):
                break
        except Exception:
            continue
    by_market = {}
    for ident, value in results.items():
        by_market.setdefault(value["market"]["symbol"], []).append(ident)
    for matches in by_market.values():
        if len(matches) > 1:
            for ident in matches:
                del results[ident]
    return results


def build(rows, coverage, observations, state, now):
    if state and state.get("schemaVersion") != 1:
        raise ValueError("unsupported discovery state")
    state = state or {"schemaVersion": 1, "baselineAt": None, "assets": {}, "signals": [], "firstSeen": {}}
    first_seen = state.setdefault("firstSeen", {})
    # Recheck source age at publication after the potentially long ticker sweep.
    for row in rows:
        updated = parse(row.get("last_updated"))
        if updated is None or not 0 <= (now - updated).total_seconds() <= FRESH_SECONDS:
            if row["id"] not in coverage["staleAssets"]:
                coverage["staleAssets"].append(row["id"])
            for page in coverage["pages"]:
                if page["page"] == row["_page"] and page["status"] == "ok":
                    page["status"] = "stale"
    if coverage["staleAssets"] and coverage["status"] == "complete":
        coverage["status"] = "partial"
    complete = coverage["status"] == "complete"
    records = state["assets"]
    baseline = state["baselineAt"] is None
    seen = set()
    btc_row = next((r for r in rows if r["id"] == "bitcoin"), None)
    btc_time = parse(btc_row.get("last_updated")) if btc_row else None
    btc = btc_row.get("price_change_percentage_24h") if btc_time and 0 <= (now - btc_time).total_seconds() <= FRESH_SECONDS else None
    if type(btc) not in (int, float) or not math.isfinite(btc):
        btc = None
    output = []
    for row in sorted(rows, key=lambda r: r["market_cap_rank"]):
        ident, rank = row["id"], row["market_cap_rank"]
        seen.add(ident)
        first_seen.setdefault(ident, row["_pageObservedAt"])
        rec = records.get(ident)
        if not complete:
            entry = "unknown" if rec is None or rec.get("absent") else "known"
        elif baseline:
            entry = "baseline"
        elif rec is None:
            entry = "new"
        elif rec.get("absent"):
            entry = "reentry"
        else:
            entry = "known"
        if rec is None:
            rec = {"absent": False, "history": []}
            # Partial-only identities are not established as baseline or known.
            if complete:
                records[ident] = rec
        if complete:
            rec["absent"] = False
            if entry in ("new", "reentry"):
                rec["pending"] = {"type": entry, "detectedAt": iso(now)}
        change = row.get("price_change_percentage_24h")
        stamp = parse(row.get("last_updated"))
        fresh = stamp is not None and 0 <= (now - stamp).total_seconds() <= FRESH_SECONDS
        relative = change - btc if fresh and type(change) in (int, float) and math.isfinite(change) and btc is not None else None
        metrics = {"priceUsd": number(row.get("current_price")), "volume24hUsd": number(row.get("total_volume")),
                   "marketCapUsd": number(row.get("market_cap")), "liquidityUsd": None,
                   "relativeStrengthPct": relative}
        earlier = next((h for h in reversed(rec["history"]) if h["date"] < iso(now)[:10]), None)
        rank_movement = earlier["rank"] - rank if earlier else None
        if complete and fresh:
            daily = {"date": iso(now)[:10], "rankObservedAt": row["_pageObservedAt"], **metrics, "rank": rank}
            rec["history"] = [h for h in rec["history"] if h["date"] != daily["date"]
                              and h["date"] >= iso(now - timedelta(days=30))[:10]] + [daily]
        interval = observations.get(ident, {"market": None, "fiveMinute": None, "fifteenMinute": None,
                                             "observedAt": None, "status": "unavailable",
                                             "reason": "no_verified_market_or_candles"})
        if interval["market"]:
            verified = parse(interval["market"].get("observedAt"))
            if verified is None or not 0 <= (now - verified).total_seconds() <= FRESH_SECONDS:
                interval = {**interval, "status": "unavailable", "reason": "stale_market_identity"}
        if interval["fiveMinute"]:
            end = parse(interval["fiveMinute"]["endAt"])
            if end is None or not 0 <= (now - end).total_seconds() <= 600:
                interval = {**interval, "status": "unavailable", "reason": "stale_candles"}
        history = rec["history"]
        band = "top100" if rank <= 100 else "top500" if rank <= 500 else "top1000"
        reason = {"baseline": "Initial complete ranked baseline", "new": "New to complete ranked universe",
                  "reentry": "Returned after complete-snapshot absence", "known": "Previously observed",
                  "unknown": "Partial coverage; entry status unknown"}[entry]
        emerging = "insufficient_history"
        renewed = "insufficient_history"
        if len(history) >= 3 and earlier and rank_movement is not None and relative is not None:
            previous_price = earlier.get("priceUsd")
            renewed = ("renewed_strength" if rank_movement > 0 and relative > 0 and previous_price is not None
                       and metrics["priceUsd"] is not None and metrics["priceUsd"] > previous_price else "not_observed")
            previous_volumes = [h["volume24hUsd"] for h in history[:-1] if h.get("volume24hUsd") is not None]
            if previous_volumes and metrics["volume24hUsd"] is not None:
                emerging = ("blocked_liquidity_unavailable" if renewed == "renewed_strength" and
                            metrics["volume24hUsd"] > sum(previous_volumes)/len(previous_volumes)
                            else "not_observed")
            else:
                emerging = "volume_unavailable"
        output.append({"id": ident, "symbol": row.get("symbol"), "name": row.get("name"), "rank": rank,
                       "band": band, "reason": reason, "entry": entry, "observedAt": row.get("last_updated"),
                       "rankObservedAt": row["_pageObservedAt"],
                       "listingAt": None, "listingStatus": "unavailable", "metrics": metrics, "intervals": interval,
                       "persistenceDays": len(history), "fresh": fresh,
                       "wrapperIdentity": "unverified", "rankMovement": rank_movement,
                       "rankMovementReferenceAt": earlier.get("rankObservedAt") if earlier else None,
                       "emerging": emerging, "renewedStrength": renewed,
                       "candidateStatus": "market_verified" if interval["status"] == "available" else "paper_unavailable"})
        pending = rec.get("pending")
        if complete and pending and interval["market"] and interval["status"] == "available":
            # Keep each event, including later re-entries, with its original observation.
            kind = pending["type"]
            state["signals"].append({"version": 1, "id": ident, "type": kind, "rank": rank, "band": band,
                                     "detectedAt": pending["detectedAt"], "firstObservedAt": iso(now),
                                     "assetFirstObservedAt": first_seen[ident],
                                     "rankObservedAt": row["_pageObservedAt"],
                                     "reason": "New to complete ranked universe" if kind == "new" else "Returned after complete-snapshot absence",
                                     "market": interval["market"], "assetIdentity": {"provider": "coingecko", "id": ident}})
            del rec["pending"]
    if complete:
        for ident, rec in records.items():
            if ident not in seen:
                rec["absent"] = True
                rec.pop("pending", None)
        if baseline:
            state["baselineAt"] = iso(now)
    top = [a for a in output if a["rank"] <= 100]
    available = sum(a["intervals"]["status"] == "available" for a in top)
    by_band = {}
    for band in ("top100", "top500", "top1000"):
        group = [a for a in output if a["band"] == band]
        count = sum(a["intervals"]["status"] == "available" for a in group)
        by_band[band] = {"eligible": len(group), "available": count, "unavailable": len(group) - count}
    coverage["interval"] = {"eligible": len(top), "available": available, "unavailable": len(top)-available,
                            "byBand": by_band}
    report = {"schemaVersion": 1, "observedAt": iso(now) if rows else None,
              "coverage": coverage, "assets": output, "signals": state["signals"][-50:],
              "signalCount": len(state["signals"])}
    return report, state
