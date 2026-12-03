"""Offline paired replay of the frozen breakout rule and sustained momentum."""
import argparse
from collections import Counter, defaultdict
import json
import math
import sys

import altcoin_sampled_history as frozen

HOUR = 60 * 60_000
RULE_PUBLISHED_AT = "2026-12-03T10:13:35Z"
DEVELOPMENT_EXCLUSIONS = frozenset({"algorand"})


def challenger(bars, btc_bars):
    """Return a match, known negative, or unknown for a synchronized 13-bar row."""
    if len(bars) != 13 or len(btc_bars) != 13:
        return None
    expected_ends = [bars[-1].end - frozen.STEP * (12 - index) for index in range(13)]
    if any(bar is None for bar in [*bars, *btc_bars]):
        return None
    if any(bar.end != end for bar, end in zip(bars, expected_ends)):
        return None
    if any(bar.end != end for bar, end in zip(btc_bars, expected_ends)):
        return None
    if any(bar.market != bars[-1].market for bar in bars):
        return None
    if any(bar.market != btc_bars[-1].market for bar in btc_bars):
        return None
    if btc_bars[-1].market[2] != "BTC":
        return None
    if any(bar.market[0] != bars[-1].market[0] or bar.market[-1] != "USDT"
           for bar in btc_bars):
        return None
    if any(not all(math.isfinite(value) and value > 0
                   for value in (bar.open, bar.close))
           or not math.isfinite(bar.volume) or bar.volume < 0
           for bar in [*bars, *btc_bars]):
        return None

    positive_volumes = [bar.volume for bar in bars[:-3] if bar.volume > 0]
    if len(positive_volumes) < 9:
        return None
    recent_volume = frozen.median(bar.volume for bar in bars[-3:])
    prior_volume = frozen.median(positive_volumes[-9:])
    asset_return = bars[-1].close / bars[-7].close
    btc_return = btc_bars[-1].close / btc_bars[-7].close
    positive_transitions = sum(
        bars[index].close > bars[index - 1].close for index in range(7, 13))
    return (positive_transitions >= 4
            and 1.02 <= asset_return <= 1.06
            and asset_return - btc_return >= 0.01
            and recent_volume >= 1.3 * prior_volume)


def warning_for(ident, raw_match, published, last_warning):
    if not raw_match:
        return False
    if ident not in last_warning or published - last_warning[ident] >= HOUR:
        last_warning[ident] = published
        return True
    return False


def _publication_context(report, state, published):
    try:
        observed = frozen.millis(report["observedAt"])
        slot = report["publicationSlotMs"]
        state_ok = (
            isinstance(state, dict) and state["updatedAt"] == report["observedAt"]
            and type(slot) is int and state["publicationSlotMs"] == slot
            and slot % frozen.STEP == 0 and slot <= observed <= published
            and isinstance(state["observations"], dict)
            and isinstance(state["observations"].get("series"), dict))
        observations = state["observations"] if state_ok else {}
        return observed, slot, state_ok, observations
    except (AttributeError, KeyError, TypeError, ValueError, OverflowError):
        return 0, None, False, {}


def _row_key(record):
    return record.get("commit"), record.get("id")


def _unpaired_frozen_diagnostic(result):
    rows = [
        row for row in result["decisionRecords"]
        if row.get("classifierEligible") and type(row.get("rank")) is int
        and row["rank"] <= 100 and row.get("id") not in DEVELOPMENT_EXCLUSIONS
    ]
    outcomes = Counter(row.get("outcomeStatus") or "unknown" for row in rows)
    warnings = [row for row in rows if row.get("warning")]
    return {
        "scope": "top-100 frozen-classifier rows without the shared BTC eligibility requirement",
        "pairedComparison": False,
        "eligibleDenominator": len(rows),
        "rawMatches": sum(row.get("rawMatch") is True for row in rows),
        "warnings": len(warnings),
        "cooldownSuppressed": sum(row.get("decisionStatus") == "cooldown" for row in rows),
        "matureHits": outcomes["hit"],
        "matureMisses": outcomes["miss"],
        "unknownOutcomes": sum(
            count for status, count in outcomes.items() if status not in ("hit", "miss")),
        "falsePositives": sum(row.get("outcomeStatus") == "miss" for row in warnings),
        "warningsWithUnknownOutcome": sum(
            row.get("outcomeStatus") not in ("hit", "miss") for row in warnings),
        "rows": [{
            key: row.get(key) for key in (
                "id", "rank", "commit", "publishedMs", "rawMatch",
                "decisionStatus", "outcomeStatus", "hitAtMs",
                "hitPublicationMs", "hitPublicationCommit")
        } for row in rows],
        "warningRows": [{
            key: row.get(key) for key in (
                "id", "rank", "commit", "publishedMs", "rawMatch",
                "outcomeStatus", "hitAtMs", "hitPublicationMs",
                "hitPublicationCommit")
        } for row in warnings]
    }


def _btc_history(rows, coverage, rank_ambiguous, observed, published,
                 state_ok, observations):
    entries = rows.get("bitcoin", [])
    if (not state_ok or coverage is None or rank_ambiguous or len(entries) != 1
            or "bitcoin" in coverage["duplicateIds"]
            or "bitcoin" in coverage["staleAssets"]):
        return None
    asset = entries[0]
    if (not frozen.valid_rank(asset, observed, published) or asset.get("rank") > 100
            or asset.get("symbol", "").upper() != "BTC"
            or "btc" in coverage["duplicateSymbols"]):
        return None
    bar = frozen.extract(asset, observed, published)
    if bar is None:
        return None
    route_ids = set()
    for ident, candidates in rows.items():
        for candidate in candidates:
            try:
                market = candidate["intervals"]["market"]
                if (market["exchange"], market["symbol"]) == bar.market[:2]:
                    route_ids.add(ident)
            except (KeyError, TypeError):
                continue
    if route_ids != {"bitcoin"}:
        return None
    history = frozen.state_bars(
        observations.get("series", {}).get("bitcoin"), bar, observed)
    if history is None or len(history) < 13:
        return None
    return history[-13:]


def _outcome_counts(rows):
    counts = Counter({
        "rawMatches": 0, "warnings": 0, "cooldownSuppressed": 0,
        "matureOutcomes": 0, "unknownOutcomes": 0,
        "positiveWindows": 0, "negativeWindows": 0,
        "falsePositives": 0, "warningsWithUnknownOutcome": 0,
        "missedEvents": 0, "events": 0, "warnedEvents": 0
    })
    warnings = []
    for row in rows:
        if row["decision"] == "warning":
            outcome = row["outcomeStatus"] or "unknown"
            counts["warnings"] += 1
            counts["warning_" + outcome] += 1
            if outcome == "miss":
                counts["falsePositives"] += 1
            if outcome not in ("hit", "miss"):
                counts["warningsWithUnknownOutcome"] += 1
            warnings.append(row)
        if row["rawMatch"]:
            counts["rawMatches"] += 1
        if row["decision"] == "cooldown":
            counts["cooldownSuppressed"] += 1
        if row["outcomeStatus"] in ("hit", "miss"):
            counts["matureOutcomes"] += 1
        else:
            counts["unknownOutcomes"] += 1
        if row["outcomeStatus"] == "hit":
            counts["positiveWindows"] += 1
        elif row["outcomeStatus"] == "miss":
            counts["negativeWindows"] += 1
    return counts, warnings


def _episodes(rows):
    positive = defaultdict(list)
    for row in rows:
        if row["outcomeStatus"] == "hit":
            positive[(row["id"], tuple(row["route"]))].append(row)
    episodes = []
    for (ident, route), items in sorted(positive.items()):
        group = []
        end = None
        for row in sorted(items, key=lambda item: (item["publishedMs"], item["hitAtMs"])):
            if group and row["publishedMs"] > end:
                episodes.append(_episode(ident, route, group))
                group = []
            group.append(row)
            end = max(end, row["publishedMs"] + HOUR) if len(group) > 1 else row["publishedMs"] + HOUR
        if group:
            episodes.append(_episode(ident, route, group))
    return episodes


def _episode(ident, route, rows):
    onset = min(row["hitAtMs"] for row in rows)
    alerts = [row for row in rows
              if row["decision"] == "warning" and row["publishedMs"] < onset]
    first = min(alerts, key=lambda row: row["publishedMs"]) if alerts else None
    return {
        "id": ident,
        "route": list(route),
        "positiveWindows": len(rows),
        "firstPublicationMs": min(row["publishedMs"] for row in rows),
        "onsetMs": onset,
        "warningPublicationMs": first["publishedMs"] if first else None,
        "warningCommit": first["commit"] if first else None,
        "leadTimeMs": onset - first["publishedMs"] if first else None,
        "missed": first is None
    }


def study(publications, rule_published_at=RULE_PUBLISHED_AT):
    publications = list(publications)
    if not publications:
        raise ValueError("no archived publications")
    frozen_result = frozen.study(publications)
    decisions = {_row_key(row): row for row in frozen_result["decisionRecords"]}
    counts = Counter()
    exclusions = Counter()
    rows_out = []
    arms = {"frozenBreakout": [], "sustainedMomentum": []}
    last_warning = {name: {} for name in arms}
    prospective = []
    publication_coverage = []

    for sha, published, report, state in publications:
        if published >= frozen.millis(rule_published_at):
            prospective.append((sha, published))
        coverage = frozen.coverage(report)
        assets = defaultdict(list)
        for asset in report.get("assets", []):
            ident = asset.get("id")
            if isinstance(ident, str) and ident:
                assets[ident].append(asset)
        rank_counts = Counter(
            asset.get("rank") for values in assets.values() for asset in values
            if type(asset.get("rank")) is int)
        rank_ambiguous = (coverage is None or bool(coverage["duplicateIds"])
                          or bool(coverage.get("duplicateRanks"))
                          or any(count > 1 for count in rank_counts.values()))
        observed, slot, state_ok, observations = _publication_context(
            report, state, published)
        btc_bars = _btc_history(assets, coverage, rank_ambiguous, observed, published,
                                state_ok, observations)
        counts["publications"] += 1
        counts["reportedAssets"] += len(report.get("assets", []))
        counts["btcEvidencePublications"] += int(btc_bars is not None)
        unknown_ranks = sum(type(asset.get("rank")) is not int
                            for asset in report.get("assets", []))
        outside_top100 = sum(type(asset.get("rank")) is int and asset["rank"] > 100
                             for asset in report.get("assets", []))
        counts["unrankedAssetRows"] += unknown_ranks
        counts["outsideTop100Rows"] += outside_top100
        counts["rankAmbiguousPublications"] += int(rank_ambiguous)
        publication_coverage.append({
            "commit": sha,
            "publishedMs": published,
            "report": sha + ":spot-discovery.json",
            "state": sha + ":spot-discovery-state.json.gz" if state_ok else None,
            "reportedAssetRows": len(report.get("assets", [])),
            "reportedTop100Rows": sum(
                type(asset.get("rank")) is int and asset["rank"] <= 100
                for asset in report.get("assets", [])),
            "unrankedAssetRows": unknown_ranks,
            "outsideTop100Rows": outside_top100,
            "rankAmbiguous": rank_ambiguous,
            "synchronizedBtcHistory": btc_bars is not None
        })

        for ident, entries in assets.items():
            rank = entries[0].get("rank")
            if type(rank) is not int or rank > 100:
                continue
            counts["top100Rows"] += 1
            key = (sha, ident)
            baseline = decisions.get(key)
            row = {
                "id": ident, "rank": rank, "commit": sha,
                "duplicateCount": len(entries),
                "publishedMs": published, "observedAtMs": observed,
                "report": sha + ":spot-discovery.json",
                "state": sha + ":spot-discovery-state.json.gz",
                "evidenceClass": "archived_same_commit_publication",
                "status": "unknown", "reason": None
            }
            if baseline and ident not in DEVELOPMENT_EXCLUSIONS:
                row.update(
                    frozenDiagnosticRawMatch=baseline.get("rawMatch"),
                    frozenDiagnosticDecision=baseline.get("decisionStatus"),
                    frozenDiagnosticOutcome=baseline.get("outcomeStatus"))
            if len(entries) != 1:
                row["reason"] = "duplicate_canonical_id"
            elif ident in DEVELOPMENT_EXCLUSIONS:
                row.update(status="excluded", reason="known_development_example")
            elif ident in frozen.EXCLUDED_IDS:
                row.update(status="excluded", reason="fixed_peg_or_wrapper_exclusion")
            elif rank_ambiguous or not frozen.valid_rank(entries[0], observed, published):
                row["reason"] = "rank_unverified_or_ambiguous"
            elif baseline is None or not baseline.get("classifierEligible"):
                row["reason"] = (baseline or {}).get("reason") or "frozen_history_unavailable"
            elif btc_bars is None:
                row["reason"] = "synchronized_verified_btc_history_unavailable"
            else:
                asset = entries[0]
                bar = frozen.extract(asset, observed, published)
                asset_bars = frozen.state_bars(
                    observations.get("series", {}).get(ident), bar, observed) if bar else None
                if asset_bars is None or len(asset_bars) < 13:
                    row["reason"] = "same_commit_13_bar_history_unavailable"
                else:
                    asset_bars = asset_bars[-13:]
                    btc_window = btc_bars[-13:]
                    if (asset_bars[-1].market[0] != btc_window[-1].market[0]
                            or [item.end for item in asset_bars] !=
                            [item.end for item in btc_window]):
                        row["reason"] = "btc_route_or_bar_times_not_synchronized"
                    else:
                        matched = challenger(asset_bars, btc_window)
                        if matched is None:
                            row["reason"] = "challenger_inputs_incomplete"
                        else:
                            row.update(
                                status="eligible",
                                reason=None,
                                route=list(asset_bars[-1].market[:2]),
                                btcRoute=list(btc_window[-1].market[:2]),
                                barEndMs=asset_bars[-1].end,
                                frozenRawMatch=bool(baseline["rawMatch"]),
                                challengerRawMatch=matched,
                                outcomeStatus=baseline.get("outcomeStatus"),
                                hitAtMs=baseline.get("hitAtMs"),
                                hitPublicationMs=baseline.get("hitPublicationMs"),
                                hitPublicationCommit=baseline.get("hitPublicationCommit"),
                                outcomeEvidence=baseline.get("outcomeStatus"),
                                evaluationMode="retrospective_replay",
                                publicationStatus="real_git_publication",
                                stateEvidence="same_commit_published_state")
            if row["status"] != "eligible":
                exclusions[row["reason"]] += 1
                rows_out.append(row)
                continue

            counts["pairedEligibleRows"] += 1
            rows_out.append(row)
            for name, raw_key in (("frozenBreakout", "frozenRawMatch"),
                                  ("sustainedMomentum", "challengerRawMatch")):
                raw = row[raw_key]
                warning = warning_for(ident, raw, published, last_warning[name])
                decision = "warning" if warning else "cooldown" if raw else "no_match"
                arms[name].append({
                    **row, "decision": decision,
                    "rawMatch": raw
                })

    arm_results = {}
    counts["pairedEligibleRows"] += 0
    for name, arm_rows in arms.items():
        metrics, warnings = _outcome_counts(arm_rows)
        episodes = _episodes(arm_rows)
        metrics["eligibleDenominator"] = len(arm_rows)
        metrics["missedEvents"] = sum(episode["missed"] for episode in episodes)
        metrics["events"] = len(episodes)
        metrics["warnedEvents"] = len(episodes) - metrics["missedEvents"]
        metrics["matureHits"] = metrics["positiveWindows"]
        metrics["matureMisses"] = metrics["negativeWindows"]
        leads = [episode["leadTimeMs"] for episode in episodes
                 if episode["leadTimeMs"] is not None]
        arm_results[name] = {
            "metrics": dict(metrics),
            "meanLeadTimeMs": sum(leads) / len(leads) if leads else None,
            "episodes": episodes,
            "decisions": [{
                key: row.get(key) for key in (
                    "id", "rank", "commit", "publishedMs", "route",
                    "rawMatch", "decision", "outcomeStatus", "hitAtMs",
                    "hitPublicationMs", "hitPublicationCommit")
            } for row in arm_rows],
            "warnings": [{
                key: row.get(key) for key in (
                    "id", "rank", "commit", "publishedMs", "route",
                    "rawMatch", "decision", "outcomeStatus", "hitAtMs",
                    "hitPublicationMs", "hitPublicationCommit")
            } for row in warnings]
        }

    return {
        "protocol": "top100-sustained-momentum-paired-replay-v1",
        "source": "first-parent spot-discovery publications with copublished state",
        "replayMode": "retrospective_replay_of_real_git_publications",
        "sourceRevision": publications[-1][0],
        "window": {
            "fromCommit": publications[0][0],
            "toCommit": publications[-1][0],
            "firstPublicationMs": publications[0][1],
            "lastPublicationMs": publications[-1][1],
            "publicationCount": len(publications)
        },
        "rule": {
            "publishedAt": rule_published_at,
            "parametersTuned": False,
            "challenger": {
                "historyBars": 13,
                "positiveCloseTransitionsMinimum": 4,
                "transitionWindow": 6,
                "returnWindowMinutes": 30,
                "assetReturnPctInclusive": [2, 6],
                "btcExcessReturnPercentagePointsMinimum": 1,
                "volumeRecentBars": 3,
                "volumeBaselinePositiveBars": 9,
                "volumeRatioMinimum": 1.3,
                "cooldownMs": HOUR
            },
            "frozenClassifierCommit": frozen.CLASSIFIER_COMMIT,
            "frozenClassifierUnchanged": True,
            "evaluationRows": "intersection with verified synchronized BTC; both arms share each row",
            "overlappingEpisodeTreatment": "merge touching or overlapping one-hour positive windows per ID and route",
            "outcomeDefinition": {
                "thresholdPct": 10,
                "horizonMinutes": 60,
                "requiresEverySubsequentFiveMinutePublication": True
            },
            "developmentExampleExcluded": sorted(DEVELOPMENT_EXCLUSIONS)
        },
        "limitations": [
            "The fixed peg/wrapper exclusions are not a complete point-in-time non-peg taxonomy.",
            "A retrospective replay of a publication is not prospective validation.",
            "Git publication proves archived availability, not that an alert was delivered to an operator.",
            "BTC observations must be verified, same-exchange, same-route and synchronized; missing BTC is unknown.",
            "Warnings are observations only; no fills, orders, PnL or execution claims are modeled.",
            "ALGO is excluded from independent-validation rows and is not evidence of an actual alert."
        ],
        "prospectiveValidation": {
            "status": "available" if prospective else "no_post_rule_publication_snapshots",
            "rulePublishedAt": rule_published_at,
            "publicationCount": len(prospective),
            "firstCommit": prospective[0][0] if prospective else None,
            "lastCommit": prospective[-1][0] if prospective else None,
            "warning": "Prospective validation starts only with publications at or after rule publication."
        },
        "coverage": {
            **dict(counts),
            "btcEvidenceUnavailablePublications": counts["publications"] - counts["btcEvidencePublications"],
            "rankUnknownPublications": counts["rankAmbiguousPublications"],
            "fixedPolicyExclusions": sorted(frozen.EXCLUDED_IDS),
            "developmentExclusions": sorted(DEVELOPMENT_EXCLUSIONS),
            "exclusionsByReason": dict(sorted(exclusions.items())),
            "publicationCoverage": publication_coverage
        },
        "arms": arm_results,
        "unpairedFrozenDiagnostic": _unpaired_frozen_diagnostic(frozen_result),
        "rows": rows_out,
        "noQualifyingRows": not bool(counts["pairedEligibleRows"]),
        "noQualifyingWarnings": not any(
            result["metrics"].get("warnings", 0) for result in arm_results.values())
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--limit", type=int, default=153)
    parser.add_argument("--rule-published-at", default=RULE_PUBLISHED_AT)
    args = parser.parse_args()
    result = study(frozen.archive(args.repo, args.revision, args.limit),
                   args.rule_published_at)
    result.update(
        archiveRevision=args.revision,
        publicationLimit=args.limit,
        limitReached=result["window"]["publicationCount"] == args.limit,
        shallowRepository=frozen.subprocess.check_output(
            ["git", "-C", args.repo, "rev-parse", "--is-shallow-repository"],
            env={**frozen.os.environ, "GIT_ALLOW_PROTOCOL": "",
                 "GIT_NO_LAZY_FETCH": "1", "GIT_NO_REPLACE_OBJECTS": "1"}
        ).decode().strip() == "true")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
