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
                              expected=0, observed=0, missed=0, lastDecisionAt=None)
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
        group["integrityErrors"] += bool(cohort.get("integrityError"))
        for key in ("observed", "expected", "missed"):
            group[key] += coverage[key]
        for record in coverage["records"]:
            group["lastDecisionAt"] = max(group["lastDecisionAt"] or 0, record["decisionAt"])
    return dict(asOf=snapshot["asOf"], registeredAt=study["registeredAt"], startAt=T0,
                **result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(summarize(json.loads(args.snapshot.read_text())), indent=2))
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.exit(1, f"Coverage unavailable: {error}\n")
