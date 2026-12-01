"""Append-only weekly coverage ledger for a frozen LowVol V2 forward cohort."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

HOUR = 60 * 60 * 1000
COHORT_CONFIG_SHA256 = "28341cabf73decaf7dc273efcef6231467d6b8951d41639787c2b63b59c7b475"
LEDGER_SCHEMA = "MERIDIAN-LOWVOL-V2-WEEKLY-COVERAGE-1"


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_cohort(path):
    path = Path(path)
    if sha256(path) != COHORT_CONFIG_SHA256:
        raise ValueError("FROZEN_COHORT_CONFIG_MISMATCH")
    cohort = json.loads(path.read_text())
    if cohort.get("schemaVersion") != "MERIDIAN-LOWVOL-V2-FORWARD-COHORT-1":
        raise ValueError("UNEXPECTED_COHORT_SCHEMA")
    if cohort.get("frozenBeforeStart") is not True:
        raise ValueError("COHORT_NOT_FROZEN_BEFORE_START")
    if int(cohort["startMs"]) % (24 * HOUR) != 0:
        raise ValueError("COHORT_START_NOT_UTC_MIDNIGHT")
    if int(cohort["weekMs"]) != 7 * 24 * HOUR:
        raise ValueError("COHORT_WEEK_NOT_FROZEN_WEEK")
    if int(cohort["canonicalMaxLagMs"]) != 36 * HOUR:
        raise ValueError("COHORT_MAX_LAG_MISMATCH")
    if int(cohort["warmupStartMs"]) != int(cohort["startMs"]) - 673 * HOUR:
        raise ValueError("COHORT_WARMUP_MISMATCH")
    if int(cohort["expectedWeeks"]) != 12:
        raise ValueError("COHORT_GATE_LENGTH_MISMATCH")
    return cohort


def empty_ledger(cohort):
    start = int(cohort["startMs"])
    week = int(cohort["weekMs"])
    return {
        "schemaVersion": LEDGER_SCHEMA,
        "cohortId": cohort["cohortId"],
        "ruleset": cohort["ruleset"],
        "prospectiveStart": start,
        "updatedAt": None,
        "boundaryAttempts": [],
        "weeks": [
            {
                "index": i + 1,
                "start": start + i * week,
                "end": start + (i + 1) * week,
                "status": "PENDING",
                "attempts": [],
            }
            for i in range(int(cohort["expectedWeeks"]))
        ],
    }


def _validate_ledger(ledger, cohort):
    if (
        ledger.get("schemaVersion") != LEDGER_SCHEMA
        or ledger.get("cohortId") != cohort["cohortId"]
        or int(ledger.get("prospectiveStart", -1)) != int(cohort["startMs"])
    ):
        raise ValueError("COVERAGE_LEDGER_COHORT_MISMATCH")
    expected = empty_ledger(cohort)["weeks"]
    if ledger.get("weeks") != expected and [
        {k: row.get(k) for k in ("index", "start", "end")}
        for row in ledger.get("weeks", [])
    ] != [
        {k: row[k] for k in ("index", "start", "end")}
        for row in expected
    ]:
        raise ValueError("COVERAGE_LEDGER_WEEK_PLAN_MISMATCH")
    return ledger


def _week_status(week, now, max_lag):
    attempts = week["attempts"]
    if any(x["status"] == "MISSING" for x in attempts):
        return "MISSING"
    if any(x["status"] == "COMPLETE" and x.get("eligible") is True for x in attempts):
        return "COMPLETE"
    if any(x["status"] == "LATE" for x in attempts):
        return "LATE"
    if attempts:
        return "INCOMPLETE"
    if int(now) > int(week["end"]) + int(max_lag):
        return "MISSING"
    return "PENDING"


def prepare_ledger(cohort, previous, manifest, run_id):
    """Append this run's observed status and derive eligible forward weeks."""
    if (
        manifest.get("cohortId") != cohort["cohortId"]
        or int(manifest.get("prospectiveStart", -1)) != int(cohort["startMs"])
        or int(manifest.get("warmupStart", -1)) != int(cohort["warmupStartMs"])
        or manifest.get("ruleset") != cohort["ruleset"]
    ):
        raise ValueError("COVERAGE_MANIFEST_COHORT_MISMATCH")
    ledger = empty_ledger(cohort) if previous is None else _validate_ledger(previous, cohort)
    now = int(manifest["collectedAt"])
    cutoff = int(manifest["cutoff"])
    start = int(cohort["startMs"])
    max_lag = int(cohort["canonicalMaxLagMs"])
    source_status = str(manifest.get("collectionStatus", "INCOMPLETE"))
    errors = manifest.get("errors", [])
    digest = manifest.get("manifestPayloadSha256")

    def append(target, status, expected_at):
        attempt_id = f"{run_id}:{expected_at}"
        if any(x["attemptId"] == attempt_id for x in target):
            return
        target.append({
            "attemptId": attempt_id,
            "runId": str(run_id),
            "recordedAt": now,
            "expectedAt": int(expected_at),
            "status": status,
            "eligible": status == "COMPLETE",
            "collectionStatus": source_status,
            "sourceDigest": digest,
            "errors": list(errors),
        })

    if cutoff == start:
        if now < start or now > start + max_lag:
            status = "LATE"
        elif source_status == "COMPLETE":
            status = "COMPLETE"
        else:
            status = "INCOMPLETE"
        append(ledger["boundaryAttempts"], status, start)
    elif now > start + max_lag and not ledger["boundaryAttempts"]:
        append(ledger["boundaryAttempts"], "MISSING", start)

    for week in ledger["weeks"]:
        end = int(week["end"])
        if cutoff == end:
            if now < end or now > end + max_lag:
                status = "LATE"
            elif source_status == "COMPLETE":
                status = "COMPLETE"
            else:
                status = "INCOMPLETE"
            append(week["attempts"], status, end)
        elif now > end + max_lag and not week["attempts"]:
            append(week["attempts"], "MISSING", end)
        week["status"] = _week_status(week, now, max_lag)

    ledger["updatedAt"] = now
    boundary_status = (
        "MISSING" if any(x["status"] == "MISSING" for x in ledger["boundaryAttempts"])
        else "COMPLETE" if any(x["eligible"] for x in ledger["boundaryAttempts"])
        else "LATE" if any(x["status"] == "LATE" for x in ledger["boundaryAttempts"])
        else "INCOMPLETE" if ledger["boundaryAttempts"]
        else "PENDING"
    )
    eligible = []
    contiguous = boundary_status == "COMPLETE"
    for week in ledger["weeks"]:
        week["eligibleObservation"] = contiguous and week["status"] == "COMPLETE"
        if week["eligibleObservation"]:
            eligible.append(int(week["start"]))
        else:
            contiguous = False
    ledger["eligibleWeekStarts"] = eligible
    ledger["boundaryStatus"] = boundary_status
    return ledger, {
        "cohortId": cohort["cohortId"],
        "updatedAt": now,
        "eligibleWeekStarts": eligible,
        "weekStatuses": [
            {
                "index": row["index"],
                "start": row["start"],
                "end": row["end"],
                "status": row["status"],
                "eligibleObservation": row["eligibleObservation"],
            }
            for row in ledger["weeks"]
        ],
        "boundaryStatus": boundary_status,
    }


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")
