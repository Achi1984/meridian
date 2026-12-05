"""Report minute-stop observation counts from a saved short-radar.json (#1990)."""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

T0 = int(datetime(2026, 12, 5, tzinfo=timezone.utc).timestamp() * 1000)


def summarize(snapshot):
    study = snapshot["marketTrend"]["daytrader"]["tp1ShadowStudy"]
    result = {}
    seen = set()
    for window in ("beforeStart", "sinceStart"):
        result[window] = dict(cohorts=0, matched=0, unmatched=0, integrityErrors=0,
                              expected=0, observed=0, missed=0, lastDecisionAt=None,
                              largestNoObservationBlock=None,
                              primaryRemainders=dict(open=0, closed=0, unknown=0),
                              shadowRemainders=dict(open=0, closed=0, unknown=0))
    for cohort in study["cohorts"]:
        identity = cohort["id"]
        instrument, _, entry = identity.split(":")
        if identity in seen or instrument != "BTC-USDT-SWAP":
            raise ValueError(f"duplicate or invalid cohort: {identity}")
        seen.add(identity)
        group = result["sinceStart" if int(entry) >= T0 else "beforeStart"]
        coverage = cohort["coverage"]
        if any(type(coverage[k]) is not int or coverage[k] < 0
               for k in ("observed", "expected", "missed")):
            raise ValueError(f"invalid coverage: {identity}")
        if coverage["observed"] + coverage["missed"] != coverage["expected"]:
            raise ValueError(f"inconsistent coverage: {identity}")
        group["cohorts"] += 1
        status = cohort["comparison"]["status"]
        if status not in ("matched", "unmatched"):
            raise ValueError(f"invalid comparison: {identity}")
        group[status] += 1
        primary_closed = cohort.get("primaryClosed")
        primary = "unknown"
        if isinstance(primary_closed, bool):
            primary = "closed" if primary_closed else "open"
        shadow = cohort.get("status")
        group["primaryRemainders"][primary] += 1
        group["shadowRemainders"][shadow if shadow in ("open", "closed") else "unknown"] += 1
        group["integrityErrors"] += bool(cohort.get("integrityError"))
        for key in ("observed", "expected", "missed"):
            group[key] += coverage[key]
        for record in coverage["records"]:
            # Only the producer's explicit no_observation records identify these blocks.
            if record.get("reason") == "no_observation" and record.get("status") == "missed":
                count = record["missedCount"]
                if type(count) is not int or count < 1:
                    raise ValueError(f"invalid no_observation count: {identity}")
                largest = group["largestNoObservationBlock"]
                if largest is None or count > largest["minutes"]:
                    group["largestNoObservationBlock"] = dict(
                        cohortId=identity, scheduledAt=record["scheduledAt"],
                        decisionAt=record["decisionAt"], minutes=count)
            group["lastDecisionAt"] = max(group["lastDecisionAt"] or 0, record["decisionAt"])
    return dict(asOf=snapshot["asOf"], registeredAt=study["registeredAt"], startAt=T0,
                **result)


def compare(previous, current):
    before = summarize(previous)
    after = summarize(current)
    if before["registeredAt"] != after["registeredAt"]:
        raise ValueError("shadow registration changed")
    if before["asOf"] > after["asOf"]:
        raise ValueError("previous snapshot is newer than current snapshot")

    def index(snapshot):
        return {row["id"]: row for row in
                snapshot["marketTrend"]["daytrader"]["tp1ShadowStudy"]["cohorts"]}

    old, new = index(previous), index(current)
    changes = {window: dict(newlyMatched=[], missingCohorts=[], regressedCohorts=[])
               for window in ("beforeStart", "sinceStart")}
    for identity in sorted(old.keys() | new.keys()):
        window = "sinceStart" if int(identity.rsplit(":", 1)[1]) >= T0 else "beforeStart"
        group = changes[window]
        if identity not in new:
            group["missingCohorts"].append(identity)
            continue
        row = new[identity]
        prior = old.get(identity)
        matched = row["comparison"]["status"] == "matched"
        was_matched = prior is not None and prior["comparison"]["status"] == "matched"
        if prior and ((was_matched and not matched) or any(
                row["coverage"][k] < prior["coverage"][k]
                for k in ("observed", "expected", "missed"))):
            group["regressedCohorts"].append(identity)
        elif matched and not was_matched and not row.get("integrityError"):
            group["newlyMatched"].append(identity)
    after["changesSincePrevious"] = changes
    return after


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("--previous", type=Path, help="earlier snapshot from the same registration")
    args = parser.parse_args()
    try:
        current = json.loads(args.snapshot.read_text())
        result = compare(json.loads(args.previous.read_text()), current) if args.previous else summarize(current)
        print(json.dumps(result, indent=2))
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.exit(1, f"Coverage unavailable: {error}\n")
