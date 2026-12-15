"""Offline same-publication candle-history research; never places orders."""
import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime
import gzip
import io
import json
import math
import os
import re
from statistics import median
import subprocess
import zlib

STEP = 300_000
HOUR = 12 * STEP
CLASSIFIER_COMMIT = "98f3b8cd3e36131eca033b3232ca37e74e6f0ea4"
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
MAX_STATE_BYTES = 64_000_000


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
    """Frozen #1929 classifier at CLASSIFIER_COMMIT."""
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


def valid_rank(asset, observed, publication):
    try:
        rank, timestamp = asset["rank"], millis(asset["rankObservedAt"])
        return (type(rank) is int and 1 <= rank <= 1000
                and timestamp <= observed <= publication
                and 0 <= publication - timestamp <= HOUR)
    except (AttributeError, KeyError, TypeError, ValueError, OverflowError):
        return False


def extract(asset, observed, publication):
    try:
        symbol = asset["symbol"].upper()
        interval = asset["intervals"]
        market, candle = interval["market"], interval["fiveMinute"]
        venue, pair = market["exchange"], market["symbol"]
        start, end = (millis(candle[k]) for k in ("startAt", "endAt"))
        times = [millis(asset["observedAt"]), millis(interval["observedAt"]),
                 millis(market["observedAt"]), observed]
        valid = (
            isinstance(asset["id"], str) and bool(asset["id"]) and bool(symbol)
            and interval["status"] == "available" and market["base"] == symbol
            and market["quote"] == candle["quoteCurrency"] == "USDT"
            and (venue, market["identitySource"]) in SOURCES
            and pair == (symbol + "-USDT" if venue == "okx" else symbol + "USDT")
            and candle["source"] == CANDLE_SOURCES[venue]
            and asset["fresh"] is True and (venue, pair) == (candle["exchange"], candle["symbol"])
            and end % STEP == 0 and end - start == STEP and end <= observed
            and 0 <= publication - end <= 2 * STEP
            and all(t <= observed for t in times) and observed <= publication
            and 0 <= publication - times[2] < 72 * HOUR
            and 0 <= publication - times[1] <= 2 * STEP
            and end <= millis(interval["observedAt"]) <= observed)
        values = [candle[k] for k in ("openQuote", "closeQuote", "volumeQuote")]
        if valid and all(type(x) in (float, int) and math.isfinite(x) and x > 0 for x in values):
            return Bar(end, *values, (venue, pair, symbol, "USDT"))
    except (AttributeError, KeyError, TypeError, ValueError, OverflowError):
        pass
    return None


def state_bars(series, current, observed):
    """Require a single ordered, valid sequence and exact matching latest report bar."""
    try:
        if (series["exchange"], series["symbol"], series["quote"]) != (
                current.market[0], current.market[1], "USDT"):
            return None
        rows = series["bars"]
        if not isinstance(rows, list) or not rows:
            return None
        result = []
        for row in rows:
            if (not isinstance(row, list) or len(row) != 4 or type(row[0]) is not int
                    or row[0] % STEP or row[0] + STEP > observed
                    or not all(type(v) in (int, float) and math.isfinite(v) for v in row[1:])
                    or row[1] <= 0 or row[2] <= 0 or row[3] < 0):
                return None
            bar = Bar(row[0] + STEP, *row[1:], current.market)
            if result and bar.end <= result[-1].end:
                return None
            result.append(bar)
        if result[-1] != current:
            return None
        return result
    except (KeyError, TypeError, AttributeError, OverflowError):
        return None


def coverage(report):
    c = report.get("coverage")
    if (not isinstance(c, dict) or not isinstance(c.get("duplicateIds"), list)
            or not all(isinstance(x, str) for x in c["duplicateIds"])
            or not isinstance(c.get("staleAssets"), list)
            or not all(isinstance(x, str) for x in c["staleAssets"])
            or not isinstance(c.get("duplicateSymbols"), dict)
            or not all(isinstance(k, str) and isinstance(v, list)
                       for k, v in c["duplicateSymbols"].items())
            or ("duplicateRanks" in c and not isinstance(c["duplicateRanks"], (list, dict)))):
        return None
    return c


def band_for(rank):
    return "1-100" if rank <= 100 else "101-500" if rank <= 500 else "501-1000"


def study(publications):
    counts = defaultdict(Counter)
    decisions, observations, records = [], defaultdict(list), []
    first_values, conflicts = {}, set()
    seen_bars, unranked_bars, last_warning, latest_end = set(), set(), {}, {}
    seen_ids, commits = set(), []
    cutoff = None
    for sha, published, report, state in publications:
        if cutoff is not None and published < cutoff:
            raise ValueError("non-monotonic publication time")
        cutoff = published
        commits.append(sha)
        c = coverage(report)
        rows = defaultdict(list)
        for asset in report.get("assets", []):
            ident = asset.get("id")
            if isinstance(ident, str) and ident:
                rows[ident].append(asset)
            else:
                counts["unknown"]["invalidIdentity"] += 1
        counts["unknown"]["previouslySeenAbsent"] += len(seen_ids - rows.keys())
        seen_ids.update(rows)
        routes = defaultdict(set)
        for ident, entries in rows.items():
            for asset in entries:
                try:
                    m = asset["intervals"]["market"]
                    routes[(m["exchange"], m["symbol"])].add(ident)
                except (KeyError, TypeError):
                    pass
        rank_counts = Counter(a.get("rank") for entries in rows.values() for a in entries
                              if type(a.get("rank")) is int)
        rank_ambiguous = (c is None or bool(c["duplicateIds"]) or bool(c.get("duplicateRanks"))
                          or any(n > 1 for n in rank_counts.values()))
        try:
            observed = millis(report["observedAt"])
            slot = report["publicationSlotMs"]
            state_ok = (isinstance(state, dict) and state["updatedAt"] == report["observedAt"]
                        and type(slot) is int and state["publicationSlotMs"] == slot
                        and slot % STEP == 0 and slot <= observed <= published
                        and isinstance(state["observations"], dict)
                        and isinstance(state["observations"].get("series"), dict))
            obs = state["observations"] if state_ok else {}
        except (AttributeError, KeyError, TypeError, ValueError, OverflowError):
            observed, state_ok, obs = 0, False, {}
        attempted = obs.get("pilotAttemptId")
        if (state_ok and obs.get("pilotAttemptSlotMs") == slot
                and isinstance(attempted, str) and attempted and attempted not in rows):
            counts["unknown"]["insufficientEvidence"] += 1
            records.append({"id": attempted, "commit": sha, "publishedMs": published,
                            "rank": None, "band": "unknown", "decisionStatus": "insufficient_evidence",
                            "outcomeStatus": None, "reason": "sample_absent_from_report",
                            "report": sha + ":spot-discovery.json",
                            "state": sha + ":spot-discovery-state.json.gz"})
        for ident, entries in rows.items():
            a = entries[0]
            rank_ok = valid_rank(a, observed, published) and not rank_ambiguous
            band = band_for(a["rank"]) if rank_ok else "unknown"
            counter = counts[band]
            counter["rows"] += 1
            if ident in EXCLUDED_IDS:
                counter["policyExcluded"] += 1
                continue
            saved_obs = state.get("observations", {}) if isinstance(state, dict) else {}
            sampled = (isinstance(saved_obs, dict) and saved_obs.get("pilotAttemptSlotMs") == report.get("publicationSlotMs")
                       and saved_obs.get("pilotAttemptId") == ident)
            interval = a.get("intervals")
            top_current = (type(a.get("rank")) is int and a["rank"] <= 100
                           and isinstance(interval, dict) and bool(interval.get("fiveMinute")))
            def unavailable(reason):
                counter["insufficientEvidence"] += 1
                if sampled or top_current:
                    records.append({"id": ident, "commit": sha, "publishedMs": published,
                                    "rank": a.get("rank"), "band": band,
                                    "decisionStatus": "insufficient_evidence", "outcomeStatus": None,
                                    "reason": reason, "report": sha + ":spot-discovery.json",
                                    "state": sha + ":spot-discovery-state.json.gz"})
            counter["taxonomyUnclassified"] += 1
            if not rank_ok:
                counter["rankUnknown"] += 1
            if (c is None or len(entries) != 1
                    or ident in c["duplicateIds"] or ident in c["staleAssets"]
                    or a.get("fresh") is not True
                    or str(a.get("symbol", "")).lower() in c["duplicateSymbols"]):
                unavailable("identity_coverage_or_state")
                continue
            # A later report's own current candle can settle an earlier
            # decision even when it lacks a new sample or matching state.
            bar = extract(a, observed, published)
            verified = bar is not None and len(routes[bar.market[:2]]) == 1
            if verified:
                observations[ident].append((published, sha, bar))
                key = (ident, bar.market, bar.end)
                if first_values.setdefault(key, bar) != bar:
                    conflicts.add(key)
            if not state_ok:
                unavailable("identity_coverage_or_state")
                continue
            # Lower-rank attempts are explicitly recorded; top-100 collection uses
            # the report's current interval, with the same state agreement checks.
            if (type(a.get("rank")) is int and a["rank"] > 100
                    and (obs.get("pilotAttemptSlotMs") != slot or obs.get("pilotAttemptId") != ident)):
                unavailable("not_sampled")
                counter["notSampled"] += 1
                continue
            if not verified:
                unavailable("current_observation_or_route")
                continue
            bars = state_bars(obs.get("series", {}).get(ident), bar, observed)
            if bars is None:
                unavailable("state_series_mismatch")
                continue
            if bar.end < latest_end.get(ident, bar.end):
                unavailable("older_than_prior_observation")
                continue
            latest_end[ident] = bar.end
            counter["verifiedSamples"] += 1
            # Only current, independently reported bars support outcomes. The
            # retained array is checked for contradictions, never backfilled.
            for b in bars:
                key = (ident, b.market, b.end)
                if key in first_values and first_values[key] != b:
                    conflicts.add(key)
                else:
                    first_values.setdefault(key, b)
            key = (ident, bar.end)
            if not rank_ok:
                counter["insufficientEvidence"] += 1
                if key not in unranked_bars:
                    unranked_bars.add(key)
                    decisions.append(dict(id=ident, route=bar.market, bar=bar, baseline=[bar],
                                          commit=sha, published=published, rank=a.get("rank"),
                                          band=band, classifierEligible=False, rawMatch=None,
                                          decisionStatus="insufficient_evidence",
                                          reason="rank_unavailable_or_ambiguous", warning=False))
                continue
            if key in seen_bars:
                counter["duplicateBar"] += 1
                if sampled or top_current:
                    records.append({"id": ident, "commit": sha, "publishedMs": published,
                                    "rank": a["rank"], "band": band,
                                    "decisionStatus": "duplicate", "outcomeStatus": None,
                                    "report": sha + ":spot-discovery.json",
                                    "state": sha + ":spot-discovery-state.json.gz"})
                continue
            seen_bars.add(key)
            baseline = bars[-13:]
            raw = (None if any((ident, b.market, b.end) in conflicts for b in baseline)
                   else classify(baseline))
            warning = raw is True and (ident not in last_warning or published - last_warning[ident] >= HOUR)
            if warning:
                last_warning[ident] = published
            if raw is None:
                counter["insufficientEvidence"] += 1
            else:
                counter["eligible"] += 1
                counter["rawMatches"] += int(raw)
                counter["warnings"] += int(warning)
            decisions.append(dict(id=ident, route=bar.market, bar=bar, baseline=baseline,
                                  commit=sha, published=published, rank=a["rank"], band=band,
                                  classifierEligible=raw is not None,
                                  decisionStatus=("insufficient_evidence" if raw is None else
                                                  "warning" if warning else
                                                  "cooldown" if raw else "no_match"),
                                  rawMatch=raw, warning=warning))

    positive = defaultdict(list)
    warnings, unscored = [], []
    for item in decisions:
        ident, bar, published, band = item["id"], item["bar"], item["published"], item["band"]
        c = counts[band]
        first = (published // STEP + 1) * STEP
        ends = list(range(first, published + HOUR + 1, STEP))
        future = {}
        for when, sha, later in observations[ident]:
            if when > published and first <= later.end <= published + HOUR and later.market == bar.market:
                future.setdefault(later.end, []).append((when, sha, later))
        baseline_conflict = any((ident, b.market, b.end) in conflicts for b in item["baseline"])
        future_conflict = any((ident, bar.market, end) in conflicts for end in ends)
        if baseline_conflict or future_conflict:
            label = {"status": "conflicted"}
        elif cutoff < published + HOUR:
            label = {"status": "immature"}
        elif any(end not in future for end in ends):
            label = {"status": "unavailable"}
        else:
            hit = next((end for end in ends if future[end][0][2].close / bar.close >= 1.10), None)
            label = {"status": "hit" if hit else "miss", "hitAtMs": hit,
                     "hitPublicationMs": future[hit][0][0] if hit else None,
                     "hitPublicationCommit": future[hit][0][1] if hit else None}
        item.update(label)
        prefix = "outcome_" if item["classifierEligible"] else "unscoredOutcome_"
        c[prefix + label["status"]] += 1
        if item["classifierEligible"] and label["status"] == "hit":
            positive[(ident, bar.market)].append(item)
        if not item["classifierEligible"] and label["status"] == "hit":
            unscored.append(item)
        if item["warning"]:
            warnings.append(item)
            if label["status"] == "miss":
                c["falseAlarms"] += 1
            elif label["status"] not in ("hit", "miss"):
                c["warningsUnscored"] += 1
    events = []
    for (ident, route), items in sorted(positive.items()):
        group, end = [], None
        for item in sorted(items, key=lambda x: (x["published"], x["hitAtMs"])):
            if group and item["published"] > end:
                events.append(event(ident, route, group, counts))
                group = []
            group.append(item)
            horizon = item["published"] + HOUR
            end = max(end, horizon) if len(group) > 1 else horizon
        if group:
            events.append(event(ident, route, group, counts))
    for item in warnings:
        if item["status"] == "hit" and not item.get("credited"):
            counts[item["band"]]["lateOrUncreditedWarnings"] += 1
    keys = ("rows", "policyExcluded", "taxonomyUnclassified", "rankUnknown", "previouslySeenAbsent",
            "invalidIdentity", "insufficientEvidence", "notSampled", "verifiedSamples", "duplicateBar",
            "eligible", "rawMatches", "warnings", "falseAlarms", "warningsUnscored", "events",
            "warnedEvents", "missedEvents", "lateOrUncreditedWarnings")
    keys += tuple(prefix + status for prefix in ("outcome_", "unscoredOutcome_")
                  for status in ("hit", "miss", "immature", "unavailable", "conflicted"))
    def public(item):
        result = {k: v for k, v in item.items() if k not in ("bar", "baseline", "credited")}
        result["outcomeStatus"] = result.pop("status")
        result.update(publishedMs=item["published"], candleEndMs=item["bar"].end,
                      referenceClose=item["bar"].close,
                      report=item["commit"] + ":spot-discovery.json",
                      state=item["commit"] + ":spot-discovery-state.json.gz")
        return result
    records.extend(public(x) for x in decisions)
    counts["101-1000"] = counts["101-500"] + counts["501-1000"]
    lower_bands = {band: {key: counts[band][key] for key in keys}
                   for band in ("101-500", "501-1000")}
    return {"protocol": "sampled-history-1933-v1", "classifierCommit": CLASSIFIER_COMMIT,
            "publications": len(commits), "firstCommit": commits[0] if commits else None,
            "lastCommit": commits[-1] if commits else None, "cutoffMs": cutoff,
            "excludedIds": sorted(EXCLUDED_IDS), "conflictingHistoricalBars": len(conflicts),
            "rankBands": {band: {key: counts[band][key] for key in keys}
                          for band in ("1-100", "101-1000", "unknown")},
            "lowerRankBands": lower_bands,
            "events": events, "warnings": [public(x) for x in warnings],
            "unscoredPositiveWindows": [public(x) for x in unscored],
            "decisionRecords": records}


def event(ident, route, group, counts):
    first_hit = min(group, key=lambda x: (x["hitAtMs"], x["hitPublicationMs"]))
    onset = first_hit["hitAtMs"]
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
            "firstPublicationCommit": min(group, key=lambda x: x["published"])["commit"],
            "onsetEvidencePublicationMs": first_hit["hitPublicationMs"],
            "onsetEvidenceCommit": first_hit["hitPublicationCommit"],
            "warningCommit": earliest["commit"] if earliest else None,
            "warningPublicationMs": earliest["published"] if earliest else None,
            "barTimeLeadMs": onset - earliest["published"] if earliest else None,
            "evidenceAvailabilityLeadMs": (first_hit["hitPublicationMs"] - earliest["published"]
                                           if earliest else None)}


def archive(repo, revision, limit):
    if not re.fullmatch(r"[a-fA-F0-9]{40}", revision) or limit < 1:
        raise ValueError("full immutable SHA and positive limit required")
    def git(*args):
        return subprocess.check_output(["git", "-C", repo, *args], env={
            **os.environ, "GIT_ALLOW_PROTOCOL": "", "GIT_NO_LAZY_FETCH": "1",
            "GIT_NO_REPLACE_OBJECTS": "1"})
    records = git("log", "--first-parent", "-n", str(limit), "--format=%H %ct",
                  revision, "--", "spot-discovery.json").decode().splitlines()
    if not records:
        raise ValueError("no archived publications")
    for record in reversed(records):
        sha, stamp = record.split()
        changed = git("diff-tree", "--root", "--no-commit-id", "--name-only", "-r", sha).decode().splitlines()
        report = json.loads(git("show", sha + ":spot-discovery.json"))
        state = None
        if "spot-discovery-state.json.gz" in changed:
            try:
                packed = unpack_state(git("show", sha + ":spot-discovery-state.json.gz"))
                if packed.get("format") == 1 and isinstance(packed.get("state"), dict):
                    state = packed["state"]
            except (subprocess.CalledProcessError, OSError, EOFError, ValueError, AttributeError, zlib.error):
                pass
        yield sha, int(stamp) * 1000, report, state


def unpack_state(blob):
    with gzip.GzipFile(fileobj=io.BytesIO(blob)) as stream:
        data = stream.read(MAX_STATE_BYTES + 1)
    if len(data) > MAX_STATE_BYTES:
        raise ValueError("decompressed state exceeds limit")
    return json.loads(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--limit", type=int, default=153)
    args = parser.parse_args()
    result = study(archive(args.repo, args.revision, args.limit))
    result.update(archiveRevision=args.revision, publicationLimit=args.limit,
                  limitReached=result["publications"] == args.limit,
                  shallowRepository=subprocess.check_output(
                      ["git", "-C", args.repo, "rev-parse", "--is-shallow-repository"],
                      env={**os.environ, "GIT_ALLOW_PROTOCOL": "", "GIT_NO_LAZY_FETCH": "1",
                           "GIT_NO_REPLACE_OBJECTS": "1"}).decode().strip() == "true")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
