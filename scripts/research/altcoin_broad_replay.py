"""Offline broad-universe replay of the frozen #1929 early-warning rule."""
import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime
import json
import math
import os
import re
from statistics import median
import subprocess

STEP = 300_000
HOUR = 12 * STEP
RANK_TTL = HOUR
MAPPING_TTL = 72 * HOUR
# Explicit exclusions, not a complete taxonomy of pegged or wrapped assets.
EXCLUDED_IDS = frozenset({
    "bitcoin", "tether", "usd-coin", "usds", "dai", "ripple-usd",
    "global-dollar", "usd1-wlfi", "paypal-usd", "first-digital-usd",
    "true-usd", "frax", "ethena-usde", "tether-gold", "pax-gold",
    "wrapped-bitcoin", "weth", "wrapped-steth", "staked-ether",
    "binance-bridged-usdt-bnb-smart-chain",
})
SOURCES = {("okx", "coingecko-okex-bulk"), ("okx", "coingecko-okex-ticker"),
           ("binance", "coingecko-binance-ticker")}
CANDLE_SOURCES = {"okx": "okx-eea-history-candles", "binance": "binance-klines"}
CLASSIFIER_COMMIT = "98f3b8cd3e36131eca033b3232ca37e74e6f0ea4"
COUNT_KEYS = (
    "rows", "policyExcluded", "taxonomyUnclassified", "invalidIdentity",
    "previouslySeenAbsent", "ambiguousIdentity", "unavailableObservation",
    "ambiguousPublicationRank", "unavailableRank", "staleObservation",
    "verifiedObservations", "rankAmbiguousHistoryBars", "duplicateBar", "conflictingBar", "unavailableHistory",
    "eligible", "rawMatches", "warnings", "falseAlarms", "warningsUnscored",
    "events", "warnedEvents", "missedEvents", "lateOrUncreditedWarnings",
    "outcome_hit", "outcome_miss", "outcome_immature", "outcome_unavailable",
    "outcome_conflicted", "unscoredOutcome_hit", "unscoredOutcome_miss",
    "unscoredOutcome_immature", "unscoredOutcome_unavailable", "unscoredOutcome_conflicted",
)


def millis(value):
    instant = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if instant.utcoffset() is None:
        raise ValueError("timezone required")
    return int(instant.timestamp() * 1000)


@dataclass(frozen=True)
class Bar:
    end: int
    open: float
    close: float
    volume: float
    market: tuple


def classify(bars):
    """Copied unchanged from #1929, commit 98f3b8cd3e36131eca033b3232ca37e74e6f0ea4."""
    if len(bars) != 13 or any(b is None for b in bars):
        return None
    current = bars[-1]
    if any(b.market != current.market or b.end != current.end - STEP * (12 - index)
           for index, b in enumerate(bars)):
        return None
    if any(not all(math.isfinite(x) and x > 0 for x in (b.open, b.close, b.volume))
           for b in bars):
        return None
    closes = [b.close for b in bars[:-1]]
    return (max(closes) / min(closes) <= 1.03
            and current.volume >= 2 * median(b.volume for b in bars[:-1])
            and current.close > max(closes) and current.close > current.open
            and current.close / closes[0] <= 1.05)


def rank_band(rank):
    return "1-100" if rank <= 100 else "101-500" if rank <= 500 else "501-1000"


def valid_rank(asset, observed, publication):
    try:
        rank = asset["rank"]
        timestamp = millis(asset["rankObservedAt"])
        return (type(rank) is int and 1 <= rank <= 1000
                and timestamp <= observed <= publication
                and 0 <= publication - timestamp <= RANK_TTL)
    except (AttributeError, KeyError, TypeError, ValueError, OverflowError):
        return False


def extract(asset, observed, publication, require_rank=True):
    try:
        ident, symbol = asset["id"], asset["symbol"].upper()
        interval = asset["intervals"]
        market, candle = interval["market"], interval["fiveMinute"]
        venue, pair = market["exchange"], market["symbol"]
        start, end = (millis(candle[k]) for k in ("startAt", "endAt"))
        times = [millis(asset["observedAt"]), millis(interval["observedAt"]),
                 millis(market["observedAt"]), observed]
        valid = (
            isinstance(ident, str) and bool(ident) and bool(symbol)
            and (not require_rank or valid_rank(asset, observed, publication))
            and interval["status"] == "available" and market["base"] == symbol
            and market["quote"] == candle["quoteCurrency"] == "USDT"
            and (venue, market["identitySource"]) in SOURCES
            and pair == (symbol + "-USDT" if venue == "okx" else symbol + "USDT")
            and candle["source"] == CANDLE_SOURCES[venue]
            and asset["fresh"] is True and (venue, pair) == (candle["exchange"], candle["symbol"])
            and end % STEP == 0 and end - start == STEP and end <= observed
            and 0 <= publication - end <= 2 * STEP
            and all(t <= observed for t in times) and observed <= publication
            and 0 <= publication - times[2] < MAPPING_TTL
            and 0 <= publication - times[1] <= 2 * STEP
            and end <= millis(interval["observedAt"]) <= observed)
        values = [candle[k] for k in ("openQuote", "closeQuote", "volumeQuote")]
        if valid and all(type(x) in (float, int) and math.isfinite(x) and x > 0 for x in values):
            return Bar(end, *values, (venue, pair, symbol, "USDT"))
    except (AttributeError, KeyError, TypeError, ValueError, OverflowError):
        pass
    return None


def outcome(bars, current, publication, cutoff):
    horizon = publication + HOUR
    if cutoff < horizon:
        return {"status": "immature"}
    first = (publication // STEP + 1) * STEP
    future = [bars.get(end) for end in range(first, horizon + 1, STEP)]
    if any(bar is None or bar.market != current.market for bar in future):
        return {"status": "unavailable"}
    hits = [b.end for b in future if b.close / current.close >= 1.10]
    return {"status": "hit" if hits else "miss",
            "hitAtMs": hits[0] if hits else None,
            "leadMs": hits[0] - publication if hits else None}


def study(publications):
    history = defaultdict(dict)
    conflicts = defaultdict(set)
    ranked_decisions = defaultdict(set)
    last_warning = {}
    seen = set()
    opportunities = []
    counts = defaultdict(Counter)
    commits = []
    cutoff = None
    for sha, publication, report in publications:
        if cutoff is not None and publication < cutoff:
            raise ValueError("non-monotonic publication time")
        cutoff = publication
        commits.append(sha)
        observed = millis(report["observedAt"])
        coverage = report.get("coverage")
        coverage_valid = (isinstance(coverage, dict)
                          and isinstance(coverage.get("duplicateIds"), list)
                          and all(isinstance(x, str) for x in coverage["duplicateIds"])
                          and isinstance(coverage.get("staleAssets"), list)
                          and all(isinstance(x, str) for x in coverage["staleAssets"])
                          and isinstance(coverage.get("duplicateSymbols"), dict)
                          and all(isinstance(k, str) and isinstance(v, list)
                                  for k, v in coverage["duplicateSymbols"].items()))
        rank_ambiguous = not coverage_valid or bool(coverage["duplicateIds"])
        duplicate_ids = set(coverage["duplicateIds"]) if coverage_valid else set()
        stale_ids = set(coverage["staleAssets"]) if coverage_valid else set()
        duplicate_symbols = coverage["duplicateSymbols"] if coverage_valid else {}
        rows = defaultdict(list)
        for asset in report["assets"]:
            ident = asset.get("id")
            if isinstance(ident, str) and ident:
                rows[ident].append(asset)
            else:
                counts["unknown"]["invalidIdentity"] += 1
        for ident in seen - rows.keys():
            counts["unknown"]["previouslySeenAbsent"] += 1
        seen.update(rows)
        routes = defaultdict(set)
        for ident, entries in rows.items():
            for asset in entries:
                try:
                    market = asset["intervals"]["market"]
                    routes[(market["exchange"], market["symbol"])].add(ident)
                except (KeyError, TypeError):
                    pass
        for ident, entries in rows.items():
            asset = entries[0]
            rank = asset.get("rank")
            rank_valid = valid_rank(asset, observed, publication)
            band = rank_band(rank) if not rank_ambiguous and rank_valid else "unknown"
            c = counts[band]
            c["rows"] += 1
            if ident in EXCLUDED_IDS:
                c["policyExcluded"] += 1
                continue
            c["taxonomyUnclassified"] += 1
            if rank_ambiguous:
                c["ambiguousPublicationRank"] += 1
            elif not rank_valid:
                c["unavailableRank"] += 1
            if not coverage_valid:
                continue
            if asset.get("fresh") is not True or ident in stale_ids:
                c["staleObservation"] += 1
                continue
            if ident in duplicate_ids or len(entries) != 1:
                c["ambiguousIdentity"] += 1
                continue
            if str(asset.get("symbol", "")).lower() in duplicate_symbols:
                c["ambiguousIdentity"] += 1
                continue
            bar = extract(asset, observed, publication, require_rank=False)
            if bar is None:
                c["unavailableObservation"] += 1
                continue
            if len(routes[bar.market[:2]]) != 1:
                c["ambiguousIdentity"] += 1
                continue
            c["verifiedObservations"] += 1
            bars = history[ident]
            if bar.end in bars:
                if bars[bar.end] != bar:
                    bars[bar.end] = None
                    conflicts[ident].add(bar.end)
                    c["conflictingBar"] += 1
                    continue
                c["duplicateBar"] += 1
                if rank_ambiguous or not rank_valid or bar.end in ranked_decisions[ident]:
                    continue
            else:
                bars[bar.end] = bar
                if rank_ambiguous:
                    c["rankAmbiguousHistoryBars"] += 1
                if rank_ambiguous or not rank_valid:
                    continue
            ranked_decisions[ident].add(bar.end)
            raw = classify([bars.get(bar.end - i * STEP) for i in range(12, -1, -1)])
            if raw is None:
                c["unavailableHistory"] += 1
                opportunities.append(dict(id=ident, route=bar.market, bar=bar, commit=sha,
                                          published=publication, candleEndMs=bar.end,
                                          referenceClose=bar.close, rank=rank, band=band,
                                          warning=False, classifierEligible=False))
                continue
            warn = raw and publication - last_warning.get(ident, -HOUR) >= HOUR
            if warn:
                last_warning[ident] = publication
            c["eligible"] += 1
            c["rawMatches"] += int(raw)
            c["warnings"] += int(warn)
            opportunities.append(dict(id=ident, route=bar.market, bar=bar, commit=sha,
                                      published=publication, candleEndMs=bar.end,
                                      referenceClose=bar.close, rank=rank, band=band, warning=warn,
                                      classifierEligible=True))

    positives = defaultdict(list)
    warnings = []
    unscored_hits = []
    for item in opportunities:
        lookback = 12 if item["classifierEligible"] else 0
        if any(item["bar"].end - i * STEP in conflicts[item["id"]]
               for i in range(lookback + 1)):
            label = {"status": "conflicted"}
        else:
            label = outcome(history[item["id"]], item["bar"], item["published"], cutoff)
        item.update(label)
        if not item["classifierEligible"]:
            counts[item["band"]]["unscoredOutcome_" + label["status"]] += 1
            if label["status"] == "hit":
                unscored_hits.append(item)
            continue
        counts[item["band"]]["outcome_" + label["status"]] += 1
        if label["status"] == "hit":
            positives[(item["id"], item["route"])].append(item)
        if item["warning"]:
            warnings.append(item)
            if label["status"] == "miss":
                counts[item["band"]]["falseAlarms"] += 1
            elif label["status"] in ("immature", "unavailable", "conflicted"):
                counts[item["band"]]["warningsUnscored"] += 1

    events = []
    for (ident, route), items in sorted(positives.items()):
        group = []
        end = None
        for item in sorted(items, key=lambda x: (x["published"], x["hitAtMs"])):
            if group and item["published"] > end:
                events.append(event(ident, route, group, counts))
                group = []
            group.append(item)
            end = max(end, item["hitAtMs"]) if len(group) > 1 else item["hitAtMs"]
        if group:
            events.append(event(ident, route, group, counts))
    for item in warnings:
        if item["status"] == "hit" and not item.get("credited"):
            counts[item["band"]]["lateOrUncreditedWarnings"] += 1
    def public(item):
        return {k: v for k, v in item.items() if k not in ("bar", "credited")}
    band_counts = {}
    for band in ("1-100", "101-500", "501-1000", "unknown"):
        c = counts[band]
        band_counts[band] = {key: c[key] for key in COUNT_KEYS}
        band_counts[band]["mature"] = c["outcome_hit"] + c["outcome_miss"]
    totals = {key: sum(c[key] for c in band_counts.values()) for key in (*COUNT_KEYS, "mature")}
    return {"protocol": "broad-universe-1929-v1", "publications": len(commits),
            "classifierCommit": CLASSIFIER_COMMIT,
            "classifierSource": ("https://github.com/Achi1984/meridian/blob/"
                                 + CLASSIFIER_COMMIT + "/scripts/research/altcoin_early_warning.py"),
            "firstCommit": commits[0] if commits else None,
            "lastCommit": commits[-1] if commits else None,
            "cutoffMs": cutoff, "excludedIds": sorted(EXCLUDED_IDS),
            "rankBands": band_counts, "totals": totals,
            "events": events, "warnings": [public(w) for w in warnings],
            "unscoredPositiveWindows": [public(x) for x in unscored_hits]}


def event(ident, route, group, counts):
    onset = min(x["hitAtMs"] for x in group)
    eligible = [x for x in group if x["warning"] and x["published"] < onset]
    earliest = min(eligible, key=lambda x: x["published"]) if eligible else None
    if earliest:
        earliest["credited"] = True
    band = min(group, key=lambda x: (x["published"], x["hitAtMs"]))["band"]
    counts[band]["events"] += 1
    counts[band]["warnedEvents" if earliest else "missedEvents"] += 1
    return {"id": ident, "route": route, "band": band, "positiveWindows": len(group),
            "firstPublicationMs": min(x["published"] for x in group), "onsetMs": onset,
            "lastHitMs": max(x["hitAtMs"] for x in group),
            "firstPublicationCommit": min(group, key=lambda x: x["published"]).get("commit"),
            "warningCommit": earliest["commit"] if earliest else None,
            "warningPublicationMs": earliest["published"] if earliest else None,
            "leadMs": onset - earliest["published"] if earliest else None}


def archive(repo, revision, limit):
    if not re.fullmatch(r"[a-fA-F0-9]{40}", revision) or limit < 1:
        raise ValueError("a full immutable commit SHA and positive limit are required")
    def git(*args):
        return subprocess.check_output(["git", "-C", repo, *args], env={
            **os.environ, "GIT_ALLOW_PROTOCOL": "", "GIT_NO_LAZY_FETCH": "1",
            "GIT_NO_REPLACE_OBJECTS": "1"})
    records = git("log", "--first-parent", "-n", str(limit), "--format=%H %ct",
                  revision, "--", "spot-discovery.json").decode().splitlines()
    if not records:
        raise ValueError("no archived publications found")
    for record in reversed(records):
        sha, stamp = record.split()
        yield sha, int(stamp) * 1000, json.loads(git("show", sha + ":spot-discovery.json"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True)
    parser.add_argument("--revision", required=True, help="Full immutable archive commit SHA")
    parser.add_argument("--limit", type=int, default=288, help="Publications including warm-up")
    args = parser.parse_args()
    result = study(archive(args.repo, args.revision, args.limit))
    result["archiveRevision"] = args.revision
    result["publicationLimit"] = args.limit
    result["limitReached"] = result["publications"] == args.limit
    result["shallowRepository"] = subprocess.check_output(
        ["git", "-C", args.repo, "rev-parse", "--is-shallow-repository"],
        env={**os.environ, "GIT_ALLOW_PROTOCOL": "", "GIT_NO_LAZY_FETCH": "1",
             "GIT_NO_REPLACE_OBJECTS": "1"}).decode().strip() == "true"
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
