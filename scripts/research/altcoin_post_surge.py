"""Offline continuation and reversal paths after verified Top-100 spot surges."""
import argparse
from collections import Counter, defaultdict
from fractions import Fraction
import json

import altcoin_sampled_history as frozen
from altcoin_sustained_momentum import _validate_rank_conflict_manifest, _manifest_affects

HOUR = 60 * 60_000
FOUR_HOURS = 4 * HOUR
TRIGGER = Fraction(11, 10)
TOUCH_UP = Fraction(105, 100)
TOUCH_DOWN = Fraction(95, 100)
REARM_BARS = 12
DEVELOPMENT_EXCLUSIONS = frozenset({"algorand"})


def _publication_samples(report, state, published):
    """Collect direct price evidence independently of rank and event eligibility."""
    assets = report.get("assets", [])
    if not isinstance(assets, list):
        return [], Counter(unknown_invalid_assets=1)
    top_rows = [asset for asset in assets
                if isinstance(asset, dict) and type(asset.get("rank")) is int
                and 1 <= asset["rank"] <= 100]
    counts = Counter(
        top100Rows=len(top_rows),
        unrankedAssetRows=sum(
            not isinstance(asset, dict) or type(asset.get("rank")) is not int
            for asset in assets),
    )
    coverage = frozen.coverage(report)
    if coverage is None:
        counts["unknown_invalid_coverage"] += len(top_rows)
        return [], counts
    try:
        observed = frozen.millis(report["observedAt"])
        slot = report["publicationSlotMs"]
        valid_state = (
            isinstance(state, dict) and state.get("updatedAt") == report["observedAt"]
            and type(slot) is int and slot % frozen.STEP == 0
            and state.get("publicationSlotMs") == slot and slot <= observed <= published
            and isinstance(state.get("observations"), dict)
            and isinstance(state["observations"].get("series"), dict))
    except (KeyError, TypeError, ValueError, OverflowError):
        observed, valid_state = 0, False
    if not valid_state:
        counts["unknown_publication_state"] += len(top_rows)
    rank_counts = Counter(asset.get("rank") for asset in assets
                          if isinstance(asset, dict) and type(asset.get("rank")) is int)
    rank_ambiguous = (bool(coverage["duplicateIds"]) or bool(coverage.get("duplicateRanks"))
                      or any(count > 1 for count in rank_counts.values()))
    proof = _validate_rank_conflict_manifest(report, coverage, assets)
    if rank_ambiguous and proof is None:
        counts["unknown_ambiguous_publication"] += len(top_rows)
    rows_by_id = defaultdict(list)
    route_owners = defaultdict(set)
    for asset in assets:
        if not isinstance(asset, dict):
            continue
        ident = asset.get("id")
        if isinstance(ident, str):
            rows_by_id[ident].append(asset)
            try:
                market = asset["intervals"]["market"]
                route_owners[(market["exchange"], market["symbol"])].add(ident)
            except (KeyError, TypeError):
                pass

    observations = state["observations"] if valid_state else {}
    samples = []
    for asset in assets:
        if not isinstance(asset, dict):
            continue
        top_rank = type(asset.get("rank")) is int and 1 <= asset["rank"] <= 100
        ident = asset.get("id")
        if isinstance(ident, str) and ident in frozen.EXCLUDED_IDS:
            counts["excluded_fixed_policy"] += int(top_rank)
            continue
        if (not isinstance(ident, str) or len(rows_by_id[ident]) != 1
                or ident in coverage["duplicateIds"] or ident in coverage["staleAssets"]
                or str(asset.get("symbol", "")).lower() in coverage["duplicateSymbols"]):
            counts["unknown_identity"] += int(top_rank)
            continue
        current = frozen.extract(asset, observed, published)
        if current is None:
            try:
                candle_end = frozen.millis(asset["intervals"]["fiveMinute"]["endAt"])
            except (KeyError, TypeError, ValueError, OverflowError):
                candle_end = None
            if candle_end is not None and candle_end <= observed and published - candle_end > 2 * frozen.STEP:
                counts["unknown_late_current_bar"] += int(top_rank)
            else:
                counts["unknown_current_observation"] += int(top_rank)
            continue
        if len(route_owners[current.market[:2]]) != 1:
            counts["unknown_ambiguous_route"] += int(top_rank)
            continue
        history = frozen.state_bars(
            observations.get("series", {}).get(ident), current, observed)
        history = (history or [])[-13:]
        fresh_top = top_rank and frozen.valid_rank(asset, observed, published)
        if top_rank and not fresh_top:
            counts["unknown_rank"] += 1
        samples.append({
            "id": ident,
            "rank": asset.get("rank"),
            "rankObservedAt": asset.get("rankObservedAt"),
            "reportedTop100": fresh_top,
            "rankCertified": fresh_top and not (
                _manifest_affects(proof, ident, asset["rank"], asset.get("symbol"))
                if proof is not None else rank_ambiguous),
            "route": current.market,
            "bar": current,
            "history": history,
            "commit": None,
            "publishedMs": published,
            "observedAtMs": observed,
        })
    return samples, counts


def _fraction(value):
    return Fraction(str(value))


def _trigger(history):
    current = history[-1]
    baseline = min(history[:-1], key=lambda bar: (_fraction(bar.close), bar.end))
    return (_fraction(current.close) >= TRIGGER * _fraction(baseline.close), baseline)


def _outcome(event, observations, conflicts, cutoff, horizon):
    published = event["availableAtMs"]
    horizon_end = published + horizon
    first_end = (published // frozen.STEP + 1) * frozen.STEP
    last_end = horizon_end // frozen.STEP * frozen.STEP
    expected = list(range(first_end, last_end + 1, frozen.STEP))
    keyed = {
        row["bar"].end: row for row in observations
        if row["publishedMs"] > published and first_end <= row["bar"].end <= last_end
        and row["route"] == tuple(event["route"]) and row["id"] == event["id"]
    }
    bars = [keyed[end] for end in expected if end in keyed]
    missing = [end for end in expected if end not in keyed]
    route = tuple(event["route"])
    conflict = any((event["id"], route, end) in conflicts
                   for end in expected + event["qualifyingCloseEndsMs"])
    complete = not missing and cutoff >= horizon_end
    reference = _fraction(event["detectionClose"])
    closes = [_fraction(row["bar"].close) for row in bars]
    partial_rise = max([Fraction(0)] + [value / reference - 1 for value in closes])
    partial_fall = min([Fraction(0)] + [value / reference - 1 for value in closes])
    prefix = []
    for end in expected:
        row = keyed.get(end)
        if row is None:
            break
        prefix.append(row)
    touch = touch_row = None
    for row in prefix:
        ratio = _fraction(row["bar"].close) / reference
        if ratio >= TOUCH_UP:
            touch, touch_row = "continuation_+5%", row
            break
        if ratio <= TOUCH_DOWN:
            touch, touch_row = "reversal_-5%", row
            break
    if touch is not None:
        touch_status = "first_touch_observed"
    elif complete:
        touch, touch_status = "neither", "complete_without_touch"
    else:
        touch_status = "unknown_before_first_touch"
    status = ("conflicted" if conflict else "complete" if complete else
              "immature" if cutoff < horizon_end else "incomplete")
    return {
        "status": status,
        "horizonMs": horizon,
        "publicationAtMs": published,
        "detectionCloseHorizonEndMs": event["detectionCloseEndMs"] + horizon,
        "windowStartAfterPublicationMs": first_end,
        "windowEndMs": horizon_end,
        "lastExpectedCloseMs": last_end,
        "asOfMs": cutoff,
        "expectedCloses": len(expected),
        "observedCloses": len(bars),
        "missingCloseEndsMs": missing,
        "returnPctAtHorizon": (
            float((_fraction(keyed[last_end]["bar"].close) / reference - 1) * 100)
            if complete and not conflict and last_end in keyed else None),
        "maxRisePct": float(partial_rise * 100) if complete and not conflict else None,
        "maxFallPct": float(partial_fall * 100) if complete and not conflict else None,
        "maxRisePctObservedSoFar": float(partial_rise * 100) if bars and not conflict else None,
        "maxFallPctObservedSoFar": float(partial_fall * 100) if bars and not conflict else None,
        "firstTouch": touch if not conflict else None,
        "firstTouchCloseEndMs": touch_row["bar"].end if touch_row and not conflict else None,
        "firstTouchAvailableAtMs": touch_row["publishedMs"] if touch_row and not conflict else None,
        "firstTouchCommit": touch_row["commit"] if touch_row and not conflict else None,
        "completeAvailableAtMs": max((row["publishedMs"] for row in bars), default=None) if complete and not conflict else None,
        "completeAvailableCommit": max(bars, key=lambda row: row["publishedMs"])["commit"] if complete and not conflict and bars else None,
        "firstTouchStatus": "conflicted" if conflict else touch_status,
        "availability": [{
            "closeEndMs": row["bar"].end,
            "close": row["bar"].close,
            "commit": row["commit"],
            "availableAtMs": row["publishedMs"],
        } for row in bars],
    }


def study(publications):
    samples, counts = [], Counter()
    commits = []
    cutoff = None
    for commit, published, report, state in publications:
        if cutoff is not None and published < cutoff:
            raise ValueError("non-monotonic publication time")
        cutoff = published
        commits.append(commit)
        rows, coverage = _publication_samples(report, state, published)
        counts.update(coverage)
        for row in rows:
            row["commit"] = commit
            samples.append(row)
    if cutoff is None:
        raise ValueError("no point-in-time verified Top-100 histories")

    evidence, first_available, conflicts, direct = {}, {}, set(), defaultdict(dict)
    events, last_end, state_by_route = [], {}, {}
    for row in samples:
        key = (row["id"], row["route"])
        current = row["bar"]
        direct[key].setdefault(current.end, row)
        for bar in [current, *row["history"]]:
            evidence_key = (*key, bar.end)
            if evidence.setdefault(evidence_key, bar) != bar:
                conflicts.add(evidence_key)
            first_available.setdefault(evidence_key, (row["commit"], row["publishedMs"]))
        if not row["reportedTop100"]:
            continue
        history = []
        for end in range(current.end, current.end - 13 * frozen.STEP, -frozen.STEP):
            bar = evidence.get((*key, end))
            if bar is None or bar.volume <= 0 or (*key, end) in conflicts:
                break
            history.append(bar)
        history.reverse()
        if len(history) == 13 and row["rankCertified"]:
            counts["verified_histories"] += 1
        elif len(history) < 13:
            counts["unknown_full_hour_history"] += 1
        if len(history) < 2:
            continue
        hit, baseline = _trigger(history)
        if row["bar"].end in last_end.get(key, set()):
            counts["duplicateOrOverlappingBarPublications"] += 1
            continue
        seen = last_end.setdefault(key, set())
        if hit or len(history) == 13:
            seen.add(row["bar"].end)
        state = state_by_route.setdefault(key, {
            "armed": True, "belowBars": 0, "lastEnd": None, "seen": False,
        })
        if state["lastEnd"] is not None and row["bar"].end < state["lastEnd"]:
            counts["unknown_out_of_order_current_bar"] += 1
            continue
        consecutive = (state["lastEnd"] is None
                       or row["bar"].end == state["lastEnd"] + frozen.STEP)
        if not consecutive:
            state["belowBars"] = 0
            state["seen"] = False
        # A first crossing at uncertain rank still consumes its price episode.
        # A subsequent rank-certified print cannot become the original trigger.
        if not hit:
            if len(history) == 13:
                state["belowBars"] += 1
                if state["belowBars"] >= REARM_BARS:
                    state["armed"] = True
                    state["seen"] = True
            else:
                state["belowBars"] = 0
        elif state["armed"]:
            events.append({
                "id": row["id"],
                "cohort": ("known_development_example" if row["id"] in DEVELOPMENT_EXCLUSIONS
                           else "independent_assets" if row["rankCertified"] else "rank_uncertain"),
                "rankStatus": "certified" if row["rankCertified"] else "reported_uncertified",
                "qualifyingCloseEndsMs": [bar.end for bar in history if bar.end >= baseline.end],
                "qualifyingEvidence": [
                    {"closeEndMs": bar.end, "close": bar.close,
                     "commit": first_available[(*key, bar.end)][0],
                     "availableAtMs": first_available[(*key, bar.end)][1]}
                    for bar in history if bar.end >= baseline.end],
                "rank": row["rank"],
                "route": list(row["route"]),
                "baselineCloseEndMs": baseline.end,
                "baselineClose": baseline.close,
                "baselineAvailability": {
                    "commit": row["commit"],
                    "availableAtMs": row["publishedMs"],
                },
                "baselineReturnPct": float(
                    (_fraction(row["bar"].close) / _fraction(baseline.close) - 1) * 100),
                "venue": row["route"][0],
                "rankObservedAt": row["rankObservedAt"],
                "detectionCloseEndMs": row["bar"].end,
                "detectionClose": row["bar"].close,
                "commit": row["commit"],
                "availableAtMs": row["publishedMs"],
                "observedAtMs": row["observedAtMs"],
                "leftBoundaryAmbiguous": not state["seen"],
                "detectionStatus": "verified_price_crossing",
            })
            state["armed"] = False
            state["belowBars"] = 0
        if hit:
            state["belowBars"] = 0
        state["lastEnd"] = row["bar"].end

    for event in events:
        relevant = direct[(event["id"], tuple(event["route"]))]
        observations = relevant.values()
        for horizon, label in ((HOUR, "oneHour"), (FOUR_HOURS, "fourHours")):
            event[label] = _outcome(event, observations, conflicts, cutoff, horizon)

    independent = [event for event in events if event["cohort"] == "independent_assets"]
    uncertain = [event for event in events if event["cohort"] == "rank_uncertain"]
    development = [event for event in events if event["cohort"] == "known_development_example"]

    def cohort_summary(rows):
        return {
            "events": len(rows),
            "oneHour": dict(Counter(row["oneHour"]["status"] for row in rows)),
            "fourHours": dict(Counter(row["fourHours"]["status"] for row in rows)),
            "firstTouchOneHour": dict(Counter(
                row["oneHour"]["firstTouch"] for row in rows
                if row["oneHour"]["status"] == "complete")),
            "firstTouchFourHours": dict(Counter(
                row["fourHours"]["firstTouch"] for row in rows
                if row["fourHours"]["status"] == "complete")),
        }

    return {
        "protocol": "top100-altcoin-post-surge-path-v1",
        "source": "immutable first-parent spot-discovery reports and validated same-publication state when available",
        "publicationCount": len(commits),
        "firstCommit": commits[0],
        "lastCommit": commits[-1],
        "asOfMs": cutoff,
        "rule": {
            "triggerPct": 10,
            "baseline": "lowest close in the verified, positive-volume, consecutive five-minute suffix up to one hour before detection",
            "baselineTieBreak": "earliest close end",
            "firstPublicationOnly": True,
            "rearm": "12 consecutive verified five-minute observations below the trigger",
            "outcomeHorizonsMs": [HOUR, FOUR_HOURS],
            "futureWindow": "next 12 or 48 grid closes strictly after first publication and at or before publication plus horizon",
            "firstTouchThresholdsPct": {"continuation": 5, "reversal": -5},
            "developmentExampleSeparated": sorted(DEVELOPMENT_EXCLUSIONS),
        },
        "limitations": [
            "Git commit time establishes archive availability, not exchange execution or alert delivery.",
            "A finite archive can begin inside a rally; leftBoundaryAmbiguous flags a first-sample trigger.",
            "Only independently published direct closes count in future windows; gaps, conflicts and immature paths are not interpolated.",
            "A complete-window no-touch is neither; an incomplete window cannot be called neither.",
            "Close-based thresholds are retrospective comparisons, not executable orders, strategy PnL, or changes to trading or scheduling.",
        ],
        "coverage": {**dict(counts), "conflictingHistoryBars": len(conflicts)},
        "cohorts": {
            "independentAssets": cohort_summary(independent),
            "developmentExamples": cohort_summary(development),
            "rankUncertainIndependent": cohort_summary(uncertain),
        },
        "events": events,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, help="local clone containing data publications")
    parser.add_argument("--revision", required=True, help="full immutable publication commit SHA")
    parser.add_argument("--limit", type=int, default=153)
    args = parser.parse_args()
    result = study(frozen.archive(args.repo, args.revision, args.limit))
    result.update(
        archiveRevision=args.revision,
        publicationLimit=args.limit,
        limitReached=result["publicationCount"] == args.limit,
        shallowRepository=frozen.subprocess.check_output(
            ["git", "-C", args.repo, "rev-parse", "--is-shallow-repository"],
            env={**frozen.os.environ, "GIT_ALLOW_PROTOCOL": "",
                 "GIT_NO_LAZY_FETCH": "1", "GIT_NO_REPLACE_OBJECTS": "1"}
        ).decode().strip() == "true")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
