"""Read-only, cross-chain ranked discovery; no order or execution endpoints."""
import json
import hashlib
import math
import re
import time
from collections import Counter
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode
from urllib.error import HTTPError
from urllib.request import Request, urlopen

def okx_breakout_diagnostics(rows):
    names = ("rank", "relativeStrength", "price", "volume")
    counts = dict.fromkeys(names, 0)
    only = dict.fromkeys(names, 0)
    evaluated = passed = eligible = 0
    for row in rows:
        market = row["intervals"].get("market") or {}
        if (row["candidateStatus"] != "market_verified" or market.get("exchange") != "okx"
                or market.get("quote") != "USDT" or not market.get("base")
                or market.get("symbol") != market["base"]+"-USDT"):
            continue
        eligible += 1
        checks = row.get("breakoutChecks")
        if not checks or any(checks.get(name) is None for name in names):
            continue
        evaluated += 1
        failed = [name for name in names if not checks[name]]
        for name in failed:
            counts[name] += 1
        if len(failed) == 1:
            only[failed[0]] += 1
        if not failed:
            passed += 1
    return dict(eligible=eligible, evaluated=evaluated, incomplete=eligible-evaluated,
                passed=passed, failedByCondition=counts, soleFailure=only)


CG = "https://api.coingecko.com/api/v3"
BINANCE = "https://api.binance.com/api/v3"
PAGE_SIZE = 250
PAGES = 4
FRESH_SECONDS = 1800
MARKET_FRESH_SECONDS = 72 * 3600
WATCHLIST_DAYS = 7
WATCHLIST_LIMIT = 100
CONFLICT_MANIFEST_MAX_ROWS = 1000
CONFLICT_MANIFEST_MAX_BYTES = 16_384


def conflict_manifest(rows, pages, complete_input, outside):
    """Describe every valid raw row implicated by an ID, rank, or symbol collision."""
    id_counts = Counter(row["id"] for row in rows)
    rank_counts = Counter(row["rank"] for row in rows)
    symbol_counts = Counter(row["symbol"].lower() for row in rows
                            if isinstance(row["symbol"], str) and row["symbol"].strip())
    symbols = {}
    for row in rows:
        symbol = row["symbol"]
        if isinstance(symbol, str) and symbol.strip():
            symbols.setdefault(symbol.lower(), []).append(row["id"])
    duplicate_symbols = {
        symbol: list(dict.fromkeys(ident for ident in ids))
        for symbol, ids in sorted(symbols.items()) if symbol_counts[symbol] > 1
    }

    seen_ids, seen_ranks, legacy_duplicates = set(), set(), []
    conflicts = []
    for row in rows:
        reasons = []
        if id_counts[row["id"]] > 1:
            reasons.append("id")
        if rank_counts[row["rank"]] > 1:
            reasons.append("rank")
        symbol = row["symbol"]
        if (isinstance(symbol, str) and symbol.strip()
                and symbol_counts[symbol.lower()] > 1):
            reasons.append("symbol")
        legacy_duplicate = row["id"] in seen_ids or row["rank"] in seen_ranks
        if legacy_duplicate:
            legacy_duplicates.append(row["id"])
        else:
            seen_ids.add(row["id"])
            seen_ranks.add(row["rank"])
        if reasons:
            conflicts.append({
                "page": row["page"], "index": row["index"],
                "id": row["id"], "rank": row["rank"], "symbol": symbol,
                "conflicts": reasons, "legacyDuplicate": legacy_duplicate,
            })

    structurally_complete = (
        complete_input and len(rows) + len(outside) == PAGE_SIZE * PAGES
        and len(conflicts) <= CONFLICT_MANIFEST_MAX_ROWS
        and len(pages) == PAGES
        and all(page.get("page") == index + 1
                and page.get("expectedCount") == PAGE_SIZE
                and page.get("count") == PAGE_SIZE
                and page.get("received") == PAGE_SIZE
                and page.get("error") is None
                and page.get("schemaDiagnostic") is None
                and page.get("status") in ("ok", "stale")
                for index, page in enumerate(pages))
    )
    manifest = {
        "format": "meridian-spot-rank-conflicts-v1",
        "schemaVersion": 1,
        "complete": structurally_complete,
        "source": "coingecko-markets-pages",
        "pageCount": PAGES,
        "rawRowCount": len(rows) + len(outside),
        "outOfScope": outside,
        "maxRows": CONFLICT_MANIFEST_MAX_ROWS,
        "rows": conflicts[:CONFLICT_MANIFEST_MAX_ROWS],
        "duplicateIds": sorted(ident for ident, count in id_counts.items() if count > 1),
        "duplicateRanks": sorted(rank for rank, count in rank_counts.items() if count > 1),
        "duplicateSymbols": duplicate_symbols,
        "legacyDuplicateIds": legacy_duplicates,
    }
    raw = json.dumps(manifest, separators=(",", ":"), ensure_ascii=True)
    if len(raw) > CONFLICT_MANIFEST_MAX_BYTES:
        # Legacy diagnostics remain in report.coverage; a partial proof is unusable.
        return {"format": manifest["format"], "schemaVersion": 1,
                "complete": False, "reason": "byte_limit"}
    return manifest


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


def rank_coverage(rows, coverage, now):
    pages = coverage["pages"]
    ranks = [row.get("market_cap_rank") for row in rows]
    ids = [row.get("id") for row in rows]
    complete = (
        len(pages) == PAGES
        and all(page.get("page") == index + 1
                and page.get("status") in ("ok", "stale")
                and page.get("expectedCount") == PAGE_SIZE
                and page.get("count") == PAGE_SIZE
                and page.get("received") == PAGE_SIZE
                and page.get("accepted") == PAGE_SIZE
                and page.get("error") is None
                and page.get("schemaDiagnostic") is None
                and (observed := parse(page.get("observedAt"))) is not None
                and 0 <= (now - observed).total_seconds() <= FRESH_SECONDS
                for index, page in enumerate(pages))
        and len(rows) == 1000
        and all(isinstance(ident, str) and re.fullmatch(r"[a-z0-9_-]+", ident)
                and type(rank) is int and 1 <= rank <= 1000
                for ident, rank in zip(ids, ranks))
        and len(set(ids)) == 1000
        and set(ranks) == set(range(1, 1001))
        and not coverage.get("duplicateIds")
        and not any(row.get("_ambiguousRankOrId") for row in rows)
    )
    coverage["rankCoverage"] = {
        "status": "complete" if complete else ("partial" if rows else "unavailable"),
        "observedAssets": len(rows),
    }
    return complete


class Client:
    def __init__(self):
        self.last = {}
        self.blocked = set()

    def get(self, root, path, params=None, *, timeout=15):
        # Per-provider minimum spacing, including failed requests. No retries on 429.
        if root in self.blocked:
            raise RateLimited("provider rate limited")
        delay = 5.0 if root == CG else 0.25
        time.sleep(max(0, self.last.get(root, 0) + delay - time.monotonic()))
        self.last[root] = time.monotonic()
        url = root + path + ("?" + urlencode(params) if params else "")
        try:
            with urlopen(Request(url, headers={"User-Agent": "Meridian-discovery/1", "Accept": "application/json"}), timeout=timeout) as response:
                return json.load(response)
        except HTTPError as exc:
            if exc.code in (418, 429):
                self.blocked.add(root)
                raise RateLimited("provider rate limited", code=exc.code) from exc
            raise


class RateLimited(Exception):
    def __init__(self, message, code=None):
        super().__init__(message)
        self.code = code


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


def refresh_stale(client, assets, stale, now):
    """One bounded lookup. Preserve rank provenance and require fresh provider data."""
    wanted = set(stale)
    by_id = {}
    length = 0
    for row in assets:
        ident = row["id"]
        if ident not in wanted or row.get("_ambiguousRankOrId"):
            continue
        if len(by_id) >= 100 or length + len(ident) > 1600:
            break
        by_id[ident] = row
        length += len(ident) + 3
    if not by_id:
        return set()
    try:
        quotes = client.get(CG, "/coins/markets", {"vs_currency": "usd", "ids": ",".join(by_id),
                                                   "page": 1, "per_page": 100, "sparkline": "false"})
    except (OSError, ValueError, RateLimited):
        return set()
    checked = now or datetime.now(timezone.utc)
    if not isinstance(quotes, list) or len(quotes) > len(by_id):
        return set()
    valid = [q for q in quotes if isinstance(q, dict) and isinstance(q.get("id"), str)]
    counts = Counter(q["id"] for q in valid)
    recovered = set()
    for quote in valid:
        ident = quote["id"]
        row = by_id.get(ident)
        stamp = parse(quote.get("last_updated"))
        if (row is None or counts[ident] != 1 or stamp is None
                or not 0 <= (checked - stamp).total_seconds() <= FRESH_SECONDS
                or type(quote.get("market_cap_rank")) is not int
                or quote["market_cap_rank"] != row["market_cap_rank"]
                or not row.get("symbol") or quote.get("symbol") != row["symbol"]
                or not number(quote.get("current_price"))):
            continue
        for field in ("last_updated", "current_price", "market_cap", "total_volume",
                      "price_change_percentage_24h"):
            row[field] = quote.get(field)
        recovered.add(ident)
    return recovered


def collect(client, now=None):
    pages, assets, ids, ranks, duplicates, stale = [], [], set(), set(), [], []
    id_counts, rank_counts = Counter(), Counter()
    raw_rows, outside, complete_input = [], [], True
    limited = False
    retried = False
    for page in range(1, PAGES + 1):
        detail = {"page": page, "status": "ok", "expectedCount": PAGE_SIZE, "count": 0,
                  "received": 0, "accepted": 0, "error": None, "schemaDiagnostic": None,
                  "httpStatus": None, "observedAt": None}
        try:
            if limited:
                raise ValueError("provider rate limited")
            params = {"vs_currency": "usd", "order": "market_cap_desc",
                      "per_page": PAGE_SIZE, "page": page, "sparkline": "false"}
            rows = client.get(CG, "/coins/markets", params)
            sampled_at = now or datetime.now(timezone.utc)
            # A changing market-cap boundary can displace a rank. Never splice snapshots.
            # A duplicate rank crossing the final boundary can leave a hole
            # even if every returned rank is between 1 and 1000. Only retry
            # when a full final page can restore the complete rank set.
            cross_boundary = (
                page == PAGES and ranks == set(range(1, (page-1)*PAGE_SIZE+1))
                and isinstance(rows, list) and len(rows) == PAGE_SIZE
                and all(isinstance(r, dict) and type(r.get("market_cap_rank")) is int
                        and isinstance(r.get("id"), str) and r["id"] not in ids for r in rows)
                and len({r["id"] for r in rows}) == PAGE_SIZE
                and any(r["market_cap_rank"] in ranks for r in rows))
            if (not retried and isinstance(rows, list) and len(rows) == PAGE_SIZE
                    and (cross_boundary or any(isinstance(r, dict) and (r.get("market_cap_rank") is None
                            or type(r["market_cap_rank"]) is int and r["market_cap_rank"] > 1000)
                            for r in rows))):
                retried = True
                try:
                    retry = client.get(CG, "/coins/markets", params)
                except RateLimited:
                    limited = True
                    retry = None
                except (OSError, ValueError):
                    retry = None
                expected = set(range((page - 1) * PAGE_SIZE + 1, page * PAGE_SIZE + 1))
                if (isinstance(retry, list) and len(retry) == PAGE_SIZE
                        and all(isinstance(r, dict) and type(r.get("market_cap_rank")) is int
                                and isinstance(r.get("id"), str) and re.fullmatch(r"[a-z0-9_-]+", r["id"])
                                and r["id"] not in ids for r in retry)
                        and len({r["id"] for r in retry}) == PAGE_SIZE
                        and {r["market_cap_rank"] for r in retry} == expected):
                    rows = retry
                    sampled_at = now or datetime.now(timezone.utc)
                    detail["refetched"] = True
            detail["observedAt"] = iso(sampled_at)
            if not isinstance(rows, list):
                complete_input = False
                detail["status"] = "failed"
                detail["error"] = "unexpected_payload_shape"
                detail["schemaDiagnostic"] = {"expected": "array", "received": type(rows).__name__}
                pages.append(detail)
                continue
            detail["count"] = len(rows)
            detail["received"] = len(rows)
            if len(rows) < PAGE_SIZE:
                complete_input = False
                detail["status"] = "partial"
            elif len(rows) > PAGE_SIZE:
                complete_input = False
                detail["status"] = "failed"
                detail["error"] = "unexpected_page_length"
            for index, row in enumerate(rows[:PAGE_SIZE]):
                if not isinstance(row, dict):
                    complete_input = False
                    detail["status"] = "failed"
                    detail["error"] = "unexpected_row_shape"
                    if detail["schemaDiagnostic"] is None:
                        detail["schemaDiagnostic"] = {
                            "expected": "object", "received": type(row).__name__, "index": index}
                    continue
                ident, rank = row.get("id"), row.get("market_cap_rank")
                valid_id = isinstance(ident, str) and re.fullmatch(r"[a-z0-9_-]+", ident)
                valid_rank = type(rank) is int and 1 <= rank <= 1000
                symbol = row.get("symbol")
                valid_symbol = isinstance(symbol, str) and bool(symbol.strip())
                # Explicit unranked and positive ranks beyond the Top 1000
                # cannot own a valid rank. Their ID and symbol can still collide.
                off_list = ("market_cap_rank" in row and (rank is None or
                            type(rank) is int and rank > 1000))
                if valid_id and valid_symbol and off_list:
                    outside.append({"page": page, "index": index, "id": ident,
                                    "rank": rank, "symbol": symbol})
                elif not valid_id or not valid_rank or not valid_symbol:
                    complete_input = False
                if valid_id:
                    id_counts[ident] += 1
                if valid_rank:
                    rank_counts[rank] += 1
                if not valid_id or not valid_rank:
                    if "rejected" not in detail:
                        detail["rejected"] = {"index": index, "rank": rank if valid_rank else None,
                                              "id": ascii(ident)[:100] if isinstance(ident, str) else None}
                    if detail["status"] == "ok":
                        detail["status"] = "stale"
                    continue
                raw_rows.append({"page": page, "index": index, "id": ident,
                                 "rank": rank, "symbol": symbol if valid_symbol else None})
                if ident in ids or rank in ranks:
                    duplicates.append(ident)
                    if detail["status"] == "ok":
                        detail["status"] = "stale"
                    continue
                ids.add(ident)
                ranks.add(rank)
                updated = parse(row.get("last_updated"))
                if updated is None or not 0 <= (sampled_at - updated).total_seconds() <= FRESH_SECONDS:
                    stale.append(ident)
                    if detail["status"] == "ok":
                        detail["status"] = "stale"
                assets.append({**row, "_page": page, "_pageObservedAt": iso(sampled_at)})
                detail["accepted"] += 1
        except Exception as exc:
            complete_input = False
            detail["status"] = "failed"
            code = exc.code if isinstance(exc, (HTTPError, RateLimited)) else None
            if type(code) is int and 100 <= code <= 599:
                detail["httpStatus"] = code
            if isinstance(exc, RateLimited) or isinstance(exc, HTTPError) and exc.code in (418, 429):
                limited = True
            detail["error"] = "rate_limited" if limited else type(exc).__name__
        pages.append(detail)
    symbols = {}
    for row in assets:
        if id_counts[row["id"]] > 1 or rank_counts[row["market_cap_rank"]] > 1:
            row["_ambiguousRankOrId"] = True
        if isinstance(row.get("symbol"), str):
            symbols.setdefault(row["symbol"].lower(), []).append(row["id"])
    if stale and not limited:
        recovered = refresh_stale(client, assets, stale, now)
        if recovered:
            stale = [ident for ident in stale if ident not in recovered]
            stale_ids = set(stale)
            stale_pages = {r["_page"] for r in assets if r["id"] in stale_ids}
            for page in pages:
                if (page["status"] == "stale" and page["accepted"] == PAGE_SIZE
                        and page["page"] not in stale_pages):
                    page["status"] = "ok"
    complete = len(ids) == 1000 and ranks == set(range(1, 1001)) and all(p["status"] == "ok" for p in pages)
    manifest = conflict_manifest(raw_rows, pages, complete_input, outside)
    coverage = {"status": "complete" if complete else ("partial" if assets else "unavailable"),
                "pages": pages, "uniqueAssets": len(ids), "duplicateIds": duplicates,
                "duplicateRanks": sorted(rank for rank, count in rank_counts.items() if count > 1),
                "duplicateSymbols": {key: value for key, value in symbols.items() if len(value) > 1},
                "conflictManifest": manifest,
                "staleAssets": stale, "listings": "unavailable", "wrapperIdentity": "unverified",
                "capabilities": {"continuousIntervals": "unavailable", "markets101To1000": "unavailable",
                                 "liquidity": "unavailable"}}
    rank_coverage(assets, coverage, now or datetime.now(timezone.utc))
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


def event_id(ident, kind, detected_at, sequence):
    payload = json.dumps([ident, kind, detected_at, sequence], separators=(",", ":"), ensure_ascii=True)
    return "discovery-" + hashlib.sha256(payload.encode()).hexdigest()


def attach_market(event, observation, now):
    """Attach actual later observations without changing the discovery evidence."""
    if not isinstance(observation, dict):
        return
    market = observation.get("market")
    market_at = parse(market.get("observedAt")) if isinstance(market, dict) else None
    if market_at is None or not 0 <= (now - market_at).total_seconds() <= MARKET_FRESH_SECONDS:
        return
    previous_market = event.get("market") or {}
    previous_market_at = parse(previous_market.get("observedAt"))
    identity = lambda value: (value.get("exchange"), value.get("symbol"), value.get("quote"))
    if previous_market_at is not None and market_at < previous_market_at and identity(previous_market) != identity(market):
        return
    if previous_market_at is None or market_at >= previous_market_at:
        if previous_market and identity(previous_market) != identity(market):
            event.update({"quote": None, "quoteAt": None, "quoteStatus": "unknown",
                          "quoteReason": "market_changed"})
        event["market"] = market
        event["marketStatus"] = "verified"
        event["marketReason"] = None
    ticker = observation.get("quote")
    detected = parse(event.get("detectedAt"))
    if isinstance(ticker, dict):
        observed = parse(ticker.get("observedAt"))
        price = number(ticker.get("price"))
        previous = parse(event.get("quoteAt"))
        if (detected is not None and observed is not None and observed >= detected
                and 0 <= (now - observed).total_seconds() <= FRESH_SECONDS
                and price is not None and price > 0 and ticker.get("currency") == market.get("quote")
                and isinstance(ticker.get("source"), str) and ticker["source"]
                and (previous is None or observed > previous)):
            event["quote"] = {"price": price, "currency": ticker["currency"], "source": ticker["source"]}
            event["quoteAt"] = iso(observed)
            event["quoteStatus"] = "observed"
            event["quoteReason"] = None
    bar = observation.get("fiveMinute")
    if not isinstance(bar, dict):
        return
    quote_at = parse(bar.get("endAt"))
    quote = number(bar.get("closeQuote"))
    previous = parse(event.get("quoteAt"))
    if (detected is not None and quote_at is not None and quote_at >= detected
            and 0 <= (now - quote_at).total_seconds() <= 600
            and quote is not None and quote > 0 and (previous is None or quote_at > previous)):
        event["quote"] = {"price": quote, "currency": market.get("quote"),
                          "source": f"{market.get('exchange')}_closed_5m"}
        event["quoteAt"] = iso(quote_at)
        event["quoteStatus"] = "observed"
        event["quoteReason"] = None


def build(rows, coverage, observations, state, now):
    if state and state.get("schemaVersion") != 1:
        raise ValueError("unsupported discovery state")
    state = state or {"schemaVersion": 1, "baselineAt": None, "assets": {}, "signals": [], "firstSeen": {}}
    first_seen = state.setdefault("firstSeen", {})
    pending_entries = state.setdefault("pendingEntries", {})
    watchlist = state.setdefault("watchlist", {})
    for ident in list(watchlist):
        expires = parse(watchlist[ident].get("expiresAt"))
        if expires is None or expires <= now:
            del watchlist[ident]
    # Legacy pending events did not retain the detection rank; never invent it.
    for ident, rec in state["assets"].items():
        pending = rec.pop("pending", None)
        if pending:
            sequence = rec.get("eventSequence", 0) + 1
            rec["eventSequence"] = sequence
            detected = pending["detectedAt"]
            state["signals"].append({
                "version": 1, "eventId": event_id(ident, pending["type"], detected, sequence),
                "id": ident, "type": pending["type"], "rank": None, "band": None,
                "detectedAt": detected, "firstObservedAt": detected,
                "assetFirstObservedAt": first_seen.get(ident), "rankObservedAt": None,
                "reason": "Legacy pending event; original rank unavailable",
                "detectionCriteria": {"entry": pending["type"], "rankReason": "legacy_rank_not_recorded"},
                "market": None, "marketStatus": "unknown", "marketReason": "no_verified_market",
                "quote": None, "quoteAt": None, "quoteStatus": "unknown", "quoteReason": "no_closed_candle",
                "assetIdentity": {"provider": "coingecko", "id": ident}})
    for index, event in enumerate(state["signals"]):
        if not event.get("eventId"):
            event["eventId"] = event_id(event["id"], event["type"], event["detectedAt"], "legacy-" + str(index))
        event.setdefault("market", None)
        event.setdefault("marketStatus", "verified" if event["market"] else "unknown")
        event.setdefault("marketReason", None if event["market"] else "no_verified_market")
        event.setdefault("quote", None)
        event.setdefault("quoteAt", None)
        event.setdefault("quoteStatus", "unknown")
        event.setdefault("quoteReason", "no_closed_candle")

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
    coverage["listingReason"] = "independent_listing_source_unavailable"
    complete = rank_coverage(rows, coverage, now)
    records = state["assets"]
    baseline = state["baselineAt"] is None
    seen = set()
    btc_row = next((r for r in rows if r["id"] == "bitcoin"), None)
    page_status = {page["page"]: page["status"] for page in coverage["pages"]}
    stale_ids = set(coverage["staleAssets"])

    def usable(row):
        # A partial response can establish a present observation for a unique ID.
        # It cannot establish the absence of another asset.
        sampled = parse(row["_pageObservedAt"])
        return (sampled is not None and 0 <= (now - sampled).total_seconds() <= FRESH_SECONDS
                and page_status.get(row["_page"]) in ("ok", "stale", "partial")
                and row["id"] not in stale_ids and not row.get("_ambiguousRankOrId"))

    btc = btc_row.get("price_change_percentage_24h") if btc_row and usable(btc_row) else None
    if type(btc) not in (int, float) or not math.isfinite(btc):
        btc = None
    output = []
    freshness_counts = Counter()
    for row in sorted(rows, key=lambda r: r["market_cap_rank"]):
        ident, rank = row["id"], row["market_cap_rank"]
        seen.add(ident)
        first_seen.setdefault(ident, row["_pageObservedAt"])
        rec = records.get(ident)
        confirmed = rec is not None and rec.get("membershipConfirmed", True)
        row_usable = usable(row)
        if not complete:
            entry = "known" if confirmed and not rec.get("absent") else "unknown"
        elif baseline:
            entry = "baseline"
        elif not confirmed:
            entry = "new"
        elif rec.get("absent"):
            entry = "reentry"
        else:
            entry = "known"
        if not complete and entry == "unknown":
            page = next((p for p in coverage["pages"] if p["page"] == row["_page"]), None)
            if page and page["status"] == "ok" and row_usable:
                pending_entries.setdefault(ident, {"rank": rank, "rankObservedAt": row["_pageObservedAt"],
                                                   "detectedAt": row["_pageObservedAt"]})
        elif complete and entry in ("baseline", "known"):
            pending_entries.pop(ident, None)
        if rec is None:
            rec = {"absent": False, "history": []}
            if complete or row_usable:
                records[ident] = rec
                if not complete:
                    rec["membershipConfirmed"] = False
        if complete:
            rec.pop("membershipConfirmed", None)
            rec["absent"] = False
        change = row.get("price_change_percentage_24h")
        stamp = parse(row.get("last_updated"))
        fresh = stamp is not None and 0 <= (now - stamp).total_seconds() <= FRESH_SECONDS
        price = number(row.get("current_price"))
        price_freshness = "unknown"
        if price is not None and price > 0 and stamp is not None:
            price_freshness = "current" if fresh else "stale"
        freshness_counts[price_freshness] += 1
        relative = change - btc if row_usable and type(change) in (int, float) and math.isfinite(change) and btc is not None else None
        metrics = {"priceUsd": price, "volume24hUsd": number(row.get("total_volume")),
                   "marketCapUsd": number(row.get("market_cap")), "liquidityUsd": None,
                   "relativeStrengthPct": relative}
        # Provider timestamps determine daily market evidence. Repeated reads of
        # yesterday's price around midnight cannot create another observation day.
        day = iso(stamp)[:10] if stamp else iso(now)[:10]
        cutoff = iso(now - timedelta(days=30))[:10]
        history = [h for h in rec["history"] if h["date"] >= cutoff]
        earlier = next((h for h in reversed(history) if h["date"] < day), None)
        rank_movement = earlier["rank"] - rank if earlier and row_usable else None
        if row_usable:
            latest = history[-1] if history else {}
            latest_source = parse(latest.get("sourceUpdatedAt"))
            if latest.get("date", "") > day or (latest_source is not None and stamp < latest_source):
                row_usable = False
            else:
                daily = {"date": day, "rankObservedAt": row["_pageObservedAt"],
                         "sourceUpdatedAt": iso(stamp), **metrics, "rank": rank}
                history = [h for h in history if h["date"] < day] + [daily]
                rec["history"] = history
        interval = observations.get(ident, {"market": None, "fiveMinute": None, "fifteenMinute": None,
                                             "observedAt": None, "status": "unavailable",
                                             "reason": "no_verified_market_or_candles"})
        if interval["market"]:
            verified = parse(interval["market"].get("observedAt"))
            if verified is None or not 0 <= (now - verified).total_seconds() <= MARKET_FRESH_SECONDS:
                interval = {**interval, "status": "unavailable", "reason": "stale_market_identity"}
        if interval["fiveMinute"]:
            end = parse(interval["fiveMinute"]["endAt"])
            if end is None or not 0 <= (now - end).total_seconds() <= 600:
                interval = {**interval, "status": "unavailable", "reason": "stale_candles"}
        band = "top100" if rank <= 100 else "top500" if rank <= 500 else "top1000"
        reason = {"baseline": "Initial complete ranked baseline", "new": "New to complete ranked universe",
                  "reentry": "Returned after complete-snapshot absence", "known": "Previously observed",
                  "unknown": "Partial coverage; entry status unknown"}[entry]
        emerging = "insufficient_history"
        renewed = "insufficient_history"
        breakout = False
        checks = None
        prior_history = [h for h in history if h["date"] < day]
        if row_usable and len(prior_history) >= 2 and earlier and rank_movement is not None and relative is not None:
            previous_price = earlier.get("priceUsd")
            renewed = ("renewed_strength" if rank_movement > 0 and relative > 0 and previous_price is not None
                       and metrics["priceUsd"] is not None and metrics["priceUsd"] > previous_price else "not_observed")
            previous_volumes = [h["volume24hUsd"] for h in prior_history if h.get("volume24hUsd") is not None]
            if previous_volumes and metrics["volume24hUsd"] is not None:
                above_volume = metrics["volume24hUsd"] > sum(previous_volumes)/len(previous_volumes)
                breakout = renewed == "renewed_strength" and above_volume
                if rank <= 100:
                    checks = dict(rank=rank_movement > 0, relativeStrength=relative > 0,
                                  price=(metrics["priceUsd"] > previous_price
                                         if previous_price is not None and metrics["priceUsd"] is not None else None),
                                  volume=above_volume)
                emerging = "watchlist_liquidity_unknown" if breakout else "not_observed"
            else:
                emerging = "volume_unavailable"
        kinds = []
        if complete and entry in ("new", "reentry"):
            kinds.append((entry, {"entry": entry}))
        if row_usable:
            if breakout and not rec.get("breakoutActive"):
                kinds.append(("breakout", {"rankMovement": rank_movement, "relativeStrengthPct": relative,
                                            "priceUsd": metrics["priceUsd"],
                                            "volume24hUsd": metrics["volume24hUsd"],
                                            "referenceRank": earlier["rank"],
                                            "referencePriceUsd": earlier["priceUsd"],
                                            "referenceRankObservedAt": earlier["rankObservedAt"],
                                            "priorMeanVolume24hUsd": sum(previous_volumes) / len(previous_volumes),
                                            "liquidity": "unknown"}))
            if emerging != "insufficient_history" and emerging != "volume_unavailable":
                rec["breakoutActive"] = breakout
        for kind, criteria in kinds:
            sequence = rec.get("eventSequence", 0) + 1
            rec["eventSequence"] = sequence
            pending = pending_entries.pop(ident, None) if kind in ("new", "reentry") else None
            detected = pending["detectedAt"] if pending else iso(now)
            detection_rank = pending["rank"] if pending else rank
            rank_at = pending["rankObservedAt"] if pending else row["_pageObservedAt"]
            detection_band = "top100" if detection_rank <= 100 else "top500" if detection_rank <= 500 else "top1000"
            if pending:
                criteria = {**criteria, "confirmedAt": iso(now)}
            signal = {"version": 1, "eventId": event_id(ident, kind, detected, sequence),
                      "id": ident, "type": kind, "rank": detection_rank, "band": detection_band,
                      "detectedAt": detected, "firstObservedAt": detected,
                      "assetFirstObservedAt": first_seen[ident], "rankObservedAt": rank_at,
                      "reason": {"new": "New to complete ranked universe",
                                 "reentry": "Returned after complete-snapshot absence",
                                 "breakout": "Multi-day renewed strength and volume"}[kind],
                      "detectionCriteria": criteria, "market": None, "marketStatus": "unknown",
                      "marketReason": "no_verified_market", "quote": None, "quoteAt": None,
                      "quoteStatus": "unknown", "quoteReason": "no_closed_candle",
                      "assetIdentity": {"provider": "coingecko", "id": ident}}
            state["signals"].append(signal)
            previous = watchlist.get(ident, {})
            watchlist[ident] = {"id": ident, "addedAt": previous.get("addedAt", detected),
                                "lastDetectedAt": detected, "expiresAt": iso(now + timedelta(days=WATCHLIST_DAYS)),
                                "rank": rank, "eventId": signal["eventId"], "classification": "neutral"}
        output.append({"id": ident, "symbol": row.get("symbol"), "name": row.get("name"), "rank": rank,
                       "band": band, "reason": reason, "entry": entry, "observedAt": row.get("last_updated"),
                       "rankObservedAt": row["_pageObservedAt"],
                       "listingAt": None, "listingStatus": "unknown", "metrics": metrics, "intervals": interval,
                       "persistenceDays": len(history), "fresh": fresh,
                       "wrapperIdentity": "unverified", "rankMovement": rank_movement,
                       "rankMovementReferenceAt": earlier.get("rankObservedAt") if earlier else None,
                       **({"breakoutChecks": checks} if rank <= 100 else {}),
                       "emerging": emerging, "renewedStrength": renewed,
                       **({"classification": "neutral", "classificationReason": "liquidity_unavailable"} if breakout else {}),
                       "candidateStatus": "market_verified" if interval["status"] == "available" else "paper_unavailable"})
    if complete:
        for ident, rec in records.items():
            if ident not in seen and rec.get("membershipConfirmed", True):
                rec["absent"] = True
        for ident in set(pending_entries) - seen:
            del pending_entries[ident]
        if baseline:
            state["baselineAt"] = iso(now)
    for event in state["signals"]:
        attach_market(event, observations.get(event["id"]), now)
    if len(watchlist) > WATCHLIST_LIMIT:
        keep = sorted(watchlist, key=lambda ident: (watchlist[ident]["lastDetectedAt"], ident), reverse=True)[:WATCHLIST_LIMIT]
        state["watchlist"] = {ident: watchlist[ident] for ident in keep}
    top = [a for a in output if a["rank"] <= 100]
    coverage["top100OkxBreakout"] = okx_breakout_diagnostics(top)
    available = sum(a["intervals"]["status"] == "available" for a in top)
    by_band = {}
    for band in ("top100", "top500", "top1000"):
        group = [a for a in output if a["band"] == band]
        count = sum(a["intervals"]["status"] == "available" for a in group)
        by_band[band] = {"eligible": len(group), "available": count, "unavailable": len(group) - count}
    coverage["interval"] = {"eligible": len(top), "available": available, "unavailable": len(top)-available,
                            "byBand": by_band}
    coverage["priceFreshness"] = {status: freshness_counts[status]
                                  for status in ("current", "stale", "unknown")}
    report = {"schemaVersion": 1, "observedAt": iso(now) if rows else None,
              "coverage": coverage, "assets": output, "signals": state["signals"][-50:],
              "signalCount": len(state["signals"])}
    return report, state
