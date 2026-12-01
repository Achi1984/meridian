"""Append-only weekly coverage ledger for a frozen LowVol V2 forward cohort."""
from __future__ import annotations

import hashlib
import json
import subprocess
import time
from pathlib import Path

HOUR = 60 * 60 * 1000
CANONICAL_PUSH_BUDGET_MS = 60 * 1000
CANONICAL_PUSH_MAX_MS = 30 * 1000
CANONICAL_PUSH_MIN_MS = 1000
CANONICAL_PUSH_MARGIN_MS = 1000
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
    weeks = ledger.get("weeks")
    if not isinstance(weeks, list) or len(weeks) != len(expected):
        raise ValueError("COVERAGE_LEDGER_WEEK_PLAN_MISMATCH")
    valid_statuses = {"PENDING", "COMPLETE", "INCOMPLETE", "LATE", "MISSING"}
    attempt_ids = set()

    def validate_attempts(attempts, expected_at):
        if not isinstance(attempts, list):
            raise ValueError("COVERAGE_LEDGER_ATTEMPTS_INVALID")
        for attempt in attempts:
            expected_deadline = int(expected_at) + int(cohort["canonicalMaxLagMs"])
            if (
                not isinstance(attempt, dict)
                or attempt.get("status") not in valid_statuses
                or int(attempt.get("expectedAt", -1)) != int(expected_at)
                or not attempt.get("attemptId")
                or attempt.get("attemptId") in attempt_ids
                or attempt.get("eligible") is not (attempt.get("status") == "COMPLETE")
                or int(attempt.get("recordedAt", -1)) < 0
                or int(attempt.get("collectedAt", -1)) != int(attempt.get("recordedAt", -2))
                or int(attempt.get("writerFinalizedAt", -1)) < int(attempt.get("collectedAt", -1))
                or int(attempt.get("publicationDeadline", -1)) != expected_deadline
                or int(attempt.get("canonicalPushBudgetMs", -1)) != CANONICAL_PUSH_BUDGET_MS
            ):
                raise ValueError("COVERAGE_LEDGER_ATTEMPT_INVALID")
            if attempt["status"] == "COMPLETE" and (
                attempt.get("collectionStatus") != "COMPLETE"
                or int(attempt["collectedAt"]) < int(expected_at)
                or int(attempt["collectedAt"]) > expected_deadline - CANONICAL_PUSH_BUDGET_MS
                or int(attempt["writerFinalizedAt"]) > expected_deadline - CANONICAL_PUSH_BUDGET_MS
            ):
                raise ValueError("COVERAGE_LEDGER_COMPLETE_TIMING_INVALID")
            attempt_ids.add(attempt["attemptId"])

    for row, plan in zip(weeks, expected):
        if any(row.get(key) != plan[key] for key in ("index", "start", "end")):
            raise ValueError("COVERAGE_LEDGER_WEEK_PLAN_MISMATCH")
        if row.get("status") not in valid_statuses:
            raise ValueError("COVERAGE_LEDGER_WEEK_STATUS_INVALID")
        validate_attempts(row.get("attempts"), plan["end"])
    validate_attempts(ledger.get("boundaryAttempts"), int(cohort["startMs"]))
    return ledger


def _git(repo, *args):
    result = subprocess.run(
        ["git", "-C", str(repo), *args],
        check=False,
        capture_output=True,
    )
    if result.returncode:
        raise ValueError(f"GIT_EVIDENCE_READ_FAILED:{args[0]}")
    return result.stdout


def pin_ledger(repo, branch_ref, ledger_path, cohort):
    """Read a ledger or prove its absence at one exact fetched branch tip."""
    repo = Path(repo)
    tip = _git(repo, "rev-parse", "--verify", f"{branch_ref}^{{commit}}").decode().strip()
    listing = _git(repo, "ls-tree", "-z", tip, "--", ledger_path)
    if not listing:
        return {
            "branchRef": branch_ref,
            "tip": tip,
            "path": ledger_path,
            "state": "ABSENT",
            "blob": None,
            "ledger": None,
        }

    entry = listing.rstrip(b"\0").decode().split("\t", 1)
    if len(entry) != 2 or entry[1] != ledger_path:
        raise ValueError("CANONICAL_LEDGER_PATH_READ_FAILED")
    mode, kind, blob = entry[0].split()
    if mode != "100644" or kind != "blob":
        raise ValueError("CANONICAL_LEDGER_NOT_REGULAR_FILE")
    raw = _git(repo, "cat-file", "blob", blob)
    try:
        ledger = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("CANONICAL_LEDGER_CORRUPT") from exc
    _validate_ledger(ledger, cohort)
    return {
        "branchRef": branch_ref,
        "tip": tip,
        "path": ledger_path,
        "state": "PRESENT",
        "blob": blob,
        "ledger": ledger,
    }


def verify_ledger_pin(repo, branch_ref, ledger_path, cohort, pin):
    """Reject publication unless branch tip and ledger match the initial read."""
    if (
        not isinstance(pin, dict)
        or pin.get("branchRef") != branch_ref
        or pin.get("path") != ledger_path
        or pin.get("state") not in ("ABSENT", "PRESENT")
    ):
        raise ValueError("CANONICAL_LEDGER_PIN_INVALID")
    current = pin_ledger(repo, branch_ref, ledger_path, cohort)
    if current["tip"] != pin.get("tip"):
        raise ValueError("CANONICAL_BRANCH_TIP_CHANGED")
    if current["state"] != pin["state"] or current["blob"] != pin.get("blob"):
        raise ValueError("CANONICAL_LEDGER_CHANGED")
    return current


def publication_push_gate(ledger, run_id, cohort, now=None):
    """Bound a final canonical push by the remaining deadline for this run."""
    _validate_ledger(ledger, cohort)
    checked_at = int(time.time() * 1000) if now is None else int(now)
    attempts = list(ledger.get("boundaryAttempts", []))
    for week in ledger.get("weeks", []):
        attempts.extend(week.get("attempts", []))
    complete = [
        attempt for attempt in attempts
        if attempt.get("runId") == str(run_id)
        and attempt.get("status") == "COMPLETE"
        and attempt.get("eligible") is True
    ]
    deadlines = [
        int(attempt["publicationDeadline"])
        for attempt in complete
    ]
    if deadlines:
        remaining_ms = min(deadlines) - checked_at
        if remaining_ms <= CANONICAL_PUSH_MIN_MS + CANONICAL_PUSH_MARGIN_MS:
            raise ValueError("CANONICAL_PUBLICATION_DEADLINE_UNSAFE")
        push_timeout_ms = min(
            CANONICAL_PUSH_MAX_MS,
            remaining_ms - CANONICAL_PUSH_MARGIN_MS,
        )
    else:
        push_timeout_ms = CANONICAL_PUSH_MAX_MS
    return {
        "status": "AUTHORIZED",
        "publicationGateAt": checked_at,
        "runId": str(run_id),
        "attemptIds": [attempt["attemptId"] for attempt in complete],
        "publicationDeadlines": deadlines,
        "pushTimeoutMs": push_timeout_ms,
    }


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
    writer_finalized_at = int(manifest.get("writerFinalizedAt", now))
    cutoff = int(manifest["cutoff"])
    start = int(cohort["startMs"])
    max_lag = int(cohort["canonicalMaxLagMs"])
    source_status = str(manifest.get("collectionStatus", "INCOMPLETE"))
    errors = manifest.get("errors", [])
    digest = manifest.get("manifestPayloadSha256")

    def timing_status(expected_at):
        deadline = int(expected_at) + max_lag
        if now < int(expected_at) or writer_finalized_at < now:
            return "LATE"
        if (
            now > deadline
            or writer_finalized_at > deadline - CANONICAL_PUSH_BUDGET_MS
        ):
            return "LATE"
        return None

    def append(target, status, expected_at):
        attempt_id = f"{run_id}:{expected_at}"
        if any(x["attemptId"] == attempt_id for x in target):
            return
        target.append({
            "attemptId": attempt_id,
            "runId": str(run_id),
            "recordedAt": now,
            "collectedAt": now,
            "writerFinalizedAt": writer_finalized_at,
            "canonicalPushBudgetMs": CANONICAL_PUSH_BUDGET_MS,
            "publicationDeadline": int(expected_at) + max_lag,
            "expectedAt": int(expected_at),
            "status": status,
            "eligible": status == "COMPLETE",
            "collectionStatus": source_status,
            "sourceDigest": digest,
            "errors": list(errors),
        })

    if cutoff == start:
        late = timing_status(start)
        if late:
            status = late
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
            late = timing_status(end)
            if late:
                status = late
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
