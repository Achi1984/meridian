"""Offline first-observation audit for archived Solana scanner publications."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import json
import math
import os
import re
import subprocess


PINNED_COMMIT = "d76063eb6d9af79f39900cad65f8e7b8cd2f21ad"
SCANNER_PATH = "solana-scanner-live.json"
LEGACY_PREFIX = "solana-abc-"
SIZE_USDC = 20.0
FEE_USDC = 0.05
PHASES = ("New Pairs", "Final Stretch", "Migrated")


def _git(repo, *args):
    return subprocess.check_output(
        ["git", "-C", repo, *args],
        env={**os.environ, "GIT_ALLOW_PROTOCOL": "", "GIT_NO_LAZY_FETCH": "1",
             "GIT_NO_REPLACE_OBJECTS": "1"})


def _json_at(repo, revision, path):
    return json.loads(_git(repo, "show", f"{revision}:{path}"))


def _valid_payload(publication):
    published_ms, snapshot = publication["publishedAtMs"], publication["snapshot"]
    as_of = snapshot.get("asOf")
    candidates = snapshot.get("candidates")
    if (snapshot.get("schema") != 1 or type(as_of) is not int or as_of % 60
            or type(published_ms) is not int or not isinstance(candidates, list)
            or snapshot.get("sampled") != len(candidates)
            or any(not isinstance(row, dict) or row.get("asOf") != as_of
                   or not isinstance(row.get("mint"), str) or not row["mint"]
                   for row in candidates)):
        return False
    return True


def _valid_clock(publication):
    snapshot = publication["snapshot"]
    as_of, observed_at = snapshot["asOf"], snapshot.get("observedAt")
    return (type(observed_at) is int and as_of <= observed_at
            and observed_at * 1000 <= publication["publishedAtMs"])


def _candidate_is_alert(candidate):
    return candidate.get("reasons") == []


def _phase_at_observation(candidate, observed_at):
    evidence = candidate.get("phaseEvidence")
    if not isinstance(evidence, dict):
        return "unknown", "phase_not_recorded"
    source, at, phase = evidence.get("source"), evidence.get("observedAt"), evidence.get("phase")
    if (not isinstance(source, str) or not source.strip()
            or type(at) is not int or at != observed_at):
        return "unknown", "missing_or_noncontemporaneous_source_receipt"
    if phase not in PHASES:
        return "unknown", "unsupported_phase"
    if phase == "Migrated":
        migrated_at = evidence.get("migrationAt")
        if type(migrated_at) is not int or migrated_at > at:
            return "unknown", "migration_not_yet_observed"
    return phase, None


def _liquidity_at_observation(candidate, observed_at):
    evidence = candidate.get("liquidityEvidence")
    if not isinstance(evidence, dict):
        return None
    amount = evidence.get("liquidityUsd")
    if (not isinstance(evidence.get("source"), str) or not evidence["source"].strip()
            or type(evidence.get("observedAt")) is not int
            or evidence["observedAt"] != observed_at
            or type(amount) not in (int, float) or not math.isfinite(amount) or amount < 0):
        return None
    return amount


def _utc_day(timestamp):
    return datetime.fromtimestamp(timestamp, timezone.utc).date().isoformat()


def analyze(publications, legacy_campaigns=()):
    """Keep immutable scanner snapshots distinct from legacy account summaries."""
    publications = list(publications)
    if not publications:
        raise ValueError("no scanner publications")
    if any(a["publishedAtMs"] > b["publishedAtMs"]
           for a, b in zip(publications, publications[1:])):
        raise ValueError("non-monotonic publication timeline")

    accepted = []
    seen_times = set()
    duplicate_times = 0
    valid_payloads = 0
    duplicate_commits = set()
    candidate_rows = 0
    valid_clock_candidate_rows = 0
    summary_qualified_rows = 0
    missing_observed_at_snapshots = 0
    invalid_clock_snapshots = 0
    for publication in publications:
        if not _valid_payload(publication):
            continue
        valid_payloads += 1
        snapshot = publication["snapshot"]
        candidate_rows += len(snapshot["candidates"])
        if type(snapshot.get("qualified")) is int:
            summary_qualified_rows += snapshot["qualified"]
        if not _valid_clock(publication):
            invalid_clock_snapshots += 1
            if type(snapshot.get("observedAt")) is not int:
                missing_observed_at_snapshots += 1
            continue
        valid_clock_candidate_rows += len(snapshot["candidates"])
        observation_key = (snapshot["asOf"], snapshot["observedAt"])
        if observation_key in seen_times:
            duplicate_times += 1
            duplicate_commits.add(publication["commit"])
            continue
        seen_times.add(observation_key)
        accepted.append(publication)

    first_seen = {}
    first_alerts = {}
    phase_counts = Counter()
    comparison_phase_counts = Counter()
    comparison_rows = 0
    comparison_rows_with_liquidity = 0
    alerts_with_liquidity = 0
    duplicate_mint_times = 0
    seen_mint_times = set()
    uncertain_first_mints = set()
    uncertain_alert_mints = set()
    qualified_mints_any_clock = set()
    accepted_by_commit = {row["commit"] for row in accepted}
    for publication in publications:
        if not _valid_payload(publication):
            continue
        if publication["commit"] in duplicate_commits:
            continue
        snapshot = publication["snapshot"]
        as_of = snapshot["asOf"]
        clock_valid = publication["commit"] in accepted_by_commit
        unique_candidates = []
        for candidate in snapshot["candidates"]:
            if _candidate_is_alert(candidate):
                qualified_mints_any_clock.add(candidate["mint"])
            key = (candidate["mint"], as_of)
            if key in seen_mint_times:
                duplicate_mint_times += 1
                continue
            seen_mint_times.add(key)
            unique_candidates.append(candidate)
            previously_seen = candidate["mint"] in first_seen
            first_seen.setdefault(candidate["mint"], {
                "asOf": as_of,
                "observedAt": snapshot.get("observedAt"),
                "commit": publication["commit"],
                "alert": _candidate_is_alert(candidate),
                "clockVerified": clock_valid,
            })
            if not clock_valid:
                if not previously_seen:
                    uncertain_first_mints.add(candidate["mint"])
                if _candidate_is_alert(candidate) and candidate["mint"] not in first_alerts:
                    uncertain_alert_mints.add(candidate["mint"])
                continue
        if not clock_valid:
            continue
        shortlist = [row for row in unique_candidates if _candidate_is_alert(row)]
        shortlist_mints = [row["mint"] for row in shortlist]
        for candidate in unique_candidates:
            if (candidate["mint"] in uncertain_first_mints
                    or candidate["mint"] in uncertain_alert_mints
                    or not _candidate_is_alert(candidate)
                    or candidate["mint"] in first_alerts):
                continue
            phase, phase_reason = _phase_at_observation(
                candidate, snapshot["observedAt"])
            liquidity = _liquidity_at_observation(
                candidate, snapshot["observedAt"])
            first_alerts[candidate["mint"]] = {
                "mint": candidate["mint"],
                "symbol": candidate.get("symbol"),
                "asOf": as_of,
                "observedAt": snapshot["observedAt"],
                "commit": publication["commit"],
                "snapshotSampled": snapshot["sampled"],
                "snapshotQualified": snapshot.get("qualified"),
                "shortlistMints": shortlist_mints,
                "comparisonMints": [mint for mint in shortlist_mints
                                    if mint != candidate["mint"]],
                "shortlist": shortlist,
                "comparisonCandidates": [row for row in shortlist
                                         if row.get("mint") != candidate["mint"]],
                "phase": phase,
                "phaseEvidenceReason": phase_reason,
                "liquidityUsd": liquidity,
                "windows": candidate.get("windows") or {},
                "netResaleUsdc": candidate.get("netResaleUsdc"),
            }
            phase_counts[phase] += 1
            if liquidity is not None:
                alerts_with_liquidity += 1
            for peer in shortlist:
                if peer["mint"] == candidate["mint"]:
                    continue
                comparison_rows += 1
                peer_phase, _ = _phase_at_observation(peer, snapshot["observedAt"])
                comparison_phase_counts[peer_phase] += 1
                if _liquidity_at_observation(peer, snapshot["observedAt"]) is not None:
                    comparison_rows_with_liquidity += 1

    alerts = list(first_alerts.values())
    alerts.sort(key=lambda row: (row["asOf"], row["mint"]))
    windows = (5, 10, 30, 60, 120, 180, 360, 720)
    price_only = {}
    for minutes in windows:
        changes = [row["windows"].get(str(minutes), {}).get("changePct")
                   for row in alerts]
        changes = [value for value in changes if type(value) in (int, float)]
        price_only[str(minutes)] = {
            "observed": len(changes),
            "positive": sum(value > 0 for value in changes),
            "negative": sum(value < 0 for value in changes),
            "zero": sum(value == 0 for value in changes),
        }

    quote_values = [row["netResaleUsdc"] for row in alerts
                    if type(row["netResaleUsdc"]) in (int, float)]
    days = Counter(_utc_day(row["asOf"]) for row in alerts)
    quote_summary = {
        "targetSizeUsdc": SIZE_USDC,
        "perSideFeeUsdc": FEE_USDC,
        "alertsWithNetResaleScalar": len(quote_values),
        "alertsMissingNetResaleScalar": len(alerts) - len(quote_values),
        "netResaleMinUsdc": min(quote_values) if quote_values else None,
        "netResaleMaxUsdc": max(quote_values) if quote_values else None,
        "rawBuyQuoteAvailable": False,
        "rawSellQuoteAvailable": False,
        "quoteTimestampAvailable": False,
        "forwardExitQuoteAvailable": False,
    }

    campaigns = list(legacy_campaigns)
    account_rows = [(campaign, label, account)
                    for campaign in campaigns
                    for label, account in sorted((campaign.get("accounts") or {}).items())]
    legacy = {
        "campaignRuns": len(campaigns),
        "campaignFileVersions": sum(
            campaign.get("_archiveVersionCount", 1) for campaign in campaigns),
        "versionsByRunId": [{
            "runId": campaign.get("runId"),
            "versions": campaign.get("_archiveVersionCount", 1),
        } for campaign in campaigns],
        "accountSnapshots": len(account_rows),
        "missingExitQuotesAcrossCounterfactualAccounts": sum(
            account.get("missingExitQuotes", 0) for _, _, account in account_rows),
        "openPositionRowsAcrossCounterfactualAccounts": sum(
            len(account.get("openPositions") or []) for _, _, account in account_rows),
        "accountResults": [{
            "runId": campaign.get("runId"),
            "account": label,
            "closedTrades": account.get("closedTrades"),
            "missingExitQuotes": account.get("missingExitQuotes"),
            "openPositions": len(account.get("openPositions") or []),
            "cashIfOpenWorthZeroUsdc": account.get("cashIfOpenWorthZeroUsdc"),
            "realizedUsdc": account.get("realizedUsdc"),
            "realizedWithoutBestMintUsdc": account.get("realizedWithoutBestMintUsdc"),
        } for campaign, label, account in account_rows],
        "scannerJoinPerformed": False,
    }

    return {
        "archive": {
            "scannerPublications": len(publications),
            "structurallyValidSnapshots": valid_payloads,
            "clockValidUniqueSnapshots": len(accepted),
            "rejectedSnapshots": len(publications) - len(accepted),
            "invalidClockSnapshots": invalid_clock_snapshots,
            "missingObservedAtSnapshots": missing_observed_at_snapshots,
            "candidateRowsAcrossSnapshots": candidate_rows,
            "candidateRowsInClockValidSnapshots": valid_clock_candidate_rows,
            "snapshotQualifiedCountSum": summary_qualified_rows,
            "duplicateObservationTimes": duplicate_times,
            "duplicateMintTimes": duplicate_mint_times,
        },
        "firstObservations": {
            "distinctMints": len(first_seen),
            "clockVerifiedFirstObservations": sum(
                row["clockVerified"] for row in first_seen.values()),
            "initiallyQualifiedMints": sum(
                row["alert"] and row["clockVerified"] for row in first_seen.values()),
            "unqualifiedAtFirstObservation": sum(
                not row["alert"] and row["clockVerified"] for row in first_seen.values()),
            "unverifiedFirstObservationMints": len(uncertain_first_mints),
            "unverifiedAlertMints": len(uncertain_alert_mints),
            "unverifiedQualifiedFirstObservations": sum(
                row["alert"] and not row["clockVerified"] for row in first_seen.values()),
            "qualifiedMintsObservedAtAnyClock": len(qualified_mints_any_clock),
            "qualifiedMintsExcludedForUnverifiedFirstObservation": len(
                qualified_mints_any_clock & uncertain_first_mints),
            "qualifiedMintsExcludedForUnverifiedAlertTimestamp": len(
                qualified_mints_any_clock & uncertain_alert_mints),
        },
        "firstAlerts": {
            "distinctMints": len(alerts),
            "distinctUtcDays": len(days),
            "alertsByUtcDay": dict(sorted(days.items())),
            "sameSnapshotShortlistEntries": sum(len(row["shortlistMints"]) for row in alerts),
            "sameSnapshotComparisonCandidates": sum(len(row["comparisonMints"]) for row in alerts),
            "priceOnlyWindowChanges": price_only,
            "pointInTimeRoundTrip": quote_summary,
            "rows": alerts,
            "phaseEvidence": {
                "alertCounts": {phase: phase_counts[phase] for phase in PHASES},
                "unknownAlerts": phase_counts["unknown"],
                "contemporaneousEligibleComparisonRows": comparison_rows,
                "comparisonRowsByPhase": {
                    phase: comparison_phase_counts[phase] for phase in PHASES},
                "comparisonRowsWithUnknownPhase": comparison_phase_counts["unknown"],
                "visibleUniverseByPhase": {phase: None for phase in PHASES},
                "visibleUniverseStatus": "unknown_not_archived",
                "alertsWithContemporaneousLiquidity": alerts_with_liquidity,
                "alertsWithUnknownLiquidity": len(alerts) - alerts_with_liquidity,
                "eligibleComparisonRowsWithContemporaneousLiquidity":
                    comparison_rows_with_liquidity,
                "phaseAndLiquidityMatchedPairs": 0,
                "incrementalPhaseAdjustedUtilityEstimable": False,
            },
        },
        "legacyCampaigns": legacy,
        "inference": {
            "incrementalExecutableEdgeEstimable": False,
            "reason": (
                "The scanner archive has no raw, timestamped buy/sell quote pair or "
                "subsequent exit quote at the original bought quantity; its rolling "
                "price changes are not forward executable returns. Legacy campaign "
                "accounts are a separate cohort and were not joined to scanner alerts."
            ),
            "hypotheticalEntryNotionalUpperBoundUsdc": len(alerts) * SIZE_USDC,
            "hypotheticalEntryCashAtRiskUpperBoundUsdc": len(alerts) * (SIZE_USDC + FEE_USDC),
            "actualScannerCapitalDeployedUsdc": 0,
            "recommendation": "PARK",
        },
    }


def read_publications(repo, revision):
    if not re.fullmatch(r"[a-fA-F0-9]{40}", revision):
        raise ValueError("full immutable commit SHA required")
    resolved = _git(repo, "rev-parse", f"{revision}^{{commit}}").decode().strip()
    if resolved.lower() != revision.lower():
        raise ValueError("revision did not resolve to the requested commit")
    commits = _git(repo, "log", "--first-parent", "--reverse", "--format=%H%x09%ct",
                   revision, "--", SCANNER_PATH).decode().splitlines()
    publications = []
    for line in commits:
        commit, seconds = line.split("\t")
        publications.append({
            "commit": commit,
            "publishedAtMs": int(seconds) * 1000,
            "snapshot": _json_at(repo, commit, SCANNER_PATH),
        })
    return publications


def read_legacy_campaigns(repo, revision):
    paths = _git(repo, "ls-tree", "--name-only", revision).decode().splitlines()
    campaigns = []
    for path in paths:
        if re.fullmatch(re.escape(LEGACY_PREFIX) + r"\d+\.json", path):
            commits = _git(repo, "log", "--first-parent", "--format=%H",
                           revision, "--", path).decode().splitlines()
            if not commits:
                raise ValueError(f"campaign file has no history: {path}")
            versions = [_json_at(repo, commit, path) for commit in commits]
            run_id = int(path[len(LEGACY_PREFIX):-5])
            if any(row.get("runId") != run_id for row in versions):
                raise ValueError(f"campaign file/run ID mismatch: {path}")
            latest = versions[0]
            latest["_archiveVersionCount"] = len(versions)
            campaigns.append(latest)
    return sorted(campaigns, key=lambda campaign: campaign.get("runId", 0))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=".", help="local Meridian Git repository")
    parser.add_argument("--commit", default=PINNED_COMMIT,
                        help="full immutable paper-dashboard-data commit SHA")
    args = parser.parse_args()
    result = analyze(read_publications(args.repo, args.commit),
                     read_legacy_campaigns(args.repo, args.commit))
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
