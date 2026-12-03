"""Offline continuation and reversal paths after verified Top-100 spot surges."""
import argparse
from collections import Counter, defaultdict
from fractions import Fraction
import json

import altcoin_sampled_history as frozen

HOUR = 60 * 60_000
FOUR_HOURS = 4 * HOUR
TRIGGER = Fraction(11, 10)
TOUCH_UP = Fraction(105, 100)
TOUCH_DOWN = Fraction(95, 100)
REARM_BARS = 12
DEVELOPMENT_EXCLUSIONS = frozenset({"algorand"})


def _publication_samples(report, state, published):
    """Return only same-publication, rank-verified Top-100 histories."""
    assets = report.get("assets", [])
    if not isinstance(assets, list):
        return [], Counter(unknown_invalid_assets=1)
    top_rows = [asset for asset in assets
                if isinstance(asset, dict) and type(asset.get("rank")) is int
                and 1 <= asset["rank"] <= 100]
    counts = Counter(top100Rows=len(top_rows))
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
        return [], counts

    rank_counts = Counter(asset.get("rank") for asset in assets
                          if isinstance(asset, dict) and type(asset.get("rank")) is int)
    rank_ambiguous = (bool(coverage["duplicateIds"]) or bool(coverage.get("duplicateRanks"))
                      or any(count > 1 for count in rank_counts.values()))
    if rank_ambiguous:
        counts["unknown_ambiguous_publication"] += len(top_rows)
        return [], counts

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

    observations = state["observations"]
    samples = []
    for asset in top_rows:
        ident = asset.get("id")
        if isinstance(ident, str) and ident in frozen.EXCLUDED_IDS:
            counts["excluded_fixed_policy"] += 1
            continue
        if (not isinstance(ident, str) or len(rows_by_id[ident]) != 1
                or ident in coverage["duplicateIds"] or ident in coverage["staleAssets"]
                or str(asset.get("symbol", "")).lower() in coverage["duplicateSymbols"]):
            counts["unknown_identity"] += 1
            continue
        if not frozen.valid_rank(asset, observed, published):
            counts["unknown_rank"] += 1
            continue
        current = frozen.extract(asset, observed, published)
        if current is None:
            try:
                candle_end = frozen.millis(asset["intervals"]["fiveMinute"]["endAt"])
            except (KeyError, TypeError, ValueError, OverflowError):
                candle_end = None
            if candle_end is not None and candle_end <= observed and published - candle_end > 2 * frozen.STEP:
                counts["unknown_late_current_bar"] += 1
            else:
                counts["unknown_current_observation"] += 1
            continue
        if len(route_owners[current.market[:2]]) != 1:
            counts["unknown_ambiguous_route"] += 1
            continue
        history = frozen.state_bars(
            observations.get("series", {}).get(ident), current, observed)
        if history is None or len(history) < 13:
            counts["unknown_same_commit_history"] += 1
            continue
        history = history[-13:]
        if any(bar.end != history[-1].end - frozen.STEP * (12 - index)
               or bar.market != current.market
               or not all(value > 0 for value in (bar.open, bar.close))
               for index, bar in enumerate(history)):
            counts["unknown_gap_or_invalid_history"] += 1
            continue
        counts["verified_histories"] += 1
        samples.append({
            "id": ident,
            "rank": asset["rank"],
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
    horizon_end = event["detectionCloseEndMs"] + horizon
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
    conflict = any((event["id"], route, end) in conflicts for end in expected)
    complete = not missing and cutoff >= horizon_end
    reference = _fraction(event["detectionClose"])
    closes = [_fraction(row["bar"].close) for row in bars]
    partial_rise = max((value / reference - 1 for value in closes), default=Fraction(0))
    partial_fall = min((value / reference - 1 for value in closes), default=Fraction(0))
    prefix = []
    for end in expected:
        row = keyed.get(end)
        if row is None:
            break
        prefix.append(row)
    touch = None
    for row in prefix:
        ratio = _fraction(row["bar"].close) / reference
        if ratio >= TOUCH_UP:
            touch = "continuation_+5%"
            break
        if ratio <= TOUCH_DOWN:
            touch = "reversal_-5%"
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
        "detectionCloseHorizonEndMs": horizon_end,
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
        "maxRisePctObservedSoFar": float(partial_rise * 100),
        "maxFallPctObservedSoFar": float(partial_fall * 100),
        "firstTouch": touch if not conflict else None,
        "firstTouchStatus": "conflicted" if conflict else touch_status,
        "availability": [{
            "closeEndMs": row["bar"].end,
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
    if not samples or cutoff is None:
        raise ValueError("no point-in-time verified Top-100 histories")

    evidence, conflicts, direct = {}, set(), {}
    for row in samples:
        key = (row["id"], row["route"])
        direct.setdefault(key, {})
        for bar in row["history"]:
            evidence_key = (row["id"], row["route"], bar.end)
            if evidence_key in evidence and evidence[evidence_key] != bar:
                conflicts.add(evidence_key)
            else:
                evidence.setdefault(evidence_key, bar)
        direct[key].setdefault(row["bar"].end, row)

    events, last_end, state_by_route = [], {}, {}
    for row in samples:
        key = (row["id"], row["route"])
        if any((row["id"], row["route"], bar.end) in conflicts for bar in row["history"]):
            counts["unknown_conflicted_detection_history"] += 1
            continue
        if row["bar"].end in last_end.get(key, set()):
            counts["duplicateOrOverlappingBarPublications"] += 1
            continue
        seen = last_end.setdefault(key, set())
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
        hit, baseline = _trigger(row["history"])
        if not state["armed"]:
            if consecutive and not hit:
                state["belowBars"] += 1
                if state["belowBars"] >= REARM_BARS:
                    state["armed"] = True
                    state["belowBars"] = 0
            else:
                state["belowBars"] = 0
        elif hit:
            events.append({
                "id": row["id"],
                "cohort": ("known_development_example" if row["id"] in DEVELOPMENT_EXCLUSIONS
                           else "independent_assets"),
                "rank": row["rank"],
                "route": list(row["route"]),
                "baselineCloseEndMs": baseline.end,
                "baselineClose": baseline.close,
                "baselineReturnPct": float(
                    (_fraction(row["bar"].close) / _fraction(baseline.close) - 1) * 100),
                "detectionCloseEndMs": row["bar"].end,
                "detectionClose": row["bar"].close,
                "commit": row["commit"],
                "availableAtMs": row["publishedMs"],
                "observedAtMs": row["observedAtMs"],
                "leftBoundaryAmbiguous": not state["seen"],
                "detectionStatus": "verified",
            })
            state["armed"] = False
            state["belowBars"] = 0
        state["lastEnd"] = row["bar"].end
        state["seen"] = True

    for event in events:
        relevant = direct[(event["id"], tuple(event["route"]))]
        observations = [row for by_end in relevant.values() for row in [by_end]]
        for horizon, label in ((HOUR, "oneHour"), (FOUR_HOURS, "fourHours")):
            event[label] = _outcome(event, observations, conflicts, cutoff, horizon)

    independent = [event for event in events if event["cohort"] == "independent_assets"]
    development = [event for event in events if event["cohort"] == "known_development_example"]

    def cohort_summary(rows):
        return {
            "events": len(rows),
            "oneHour": dict(Counter(row["oneHour"]["status"] for row in rows)),
            "fourHours": dict(Counter(row["fourHours"]["status"] for row in rows)),
            "firstTouchOneHour": dict(Counter(
                row["oneHour"]["firstTouch"] for row in rows
                if row["oneHour"]["firstTouch"] is not None)),
            "firstTouchFourHours": dict(Counter(
                row["fourHours"]["firstTouch"] for row in rows
                if row["fourHours"]["firstTouch"] is not None)),
        }

    return {
        "protocol": "top100-altcoin-post-surge-path-v1",
        "source": "immutable first-parent spot-discovery publications with matching state",
        "publicationCount": len(commits),
        "firstCommit": commits[0],
        "lastCommit": commits[-1],
        "asOfMs": cutoff,
        "rule": {
            "triggerPct": 10,
            "baseline": "lowest positive close among the 12 immediately preceding consecutive five-minute closes",
            "baselineTieBreak": "earliest close end",
            "firstPublicationOnly": True,
            "rearm": "12 consecutive verified five-minute observations below the trigger",
            "outcomeHorizonsMs": [HOUR, FOUR_HOURS],
            "futureWindow": "first five-minute close strictly after publication through the horizon",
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
