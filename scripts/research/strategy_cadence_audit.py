"""Read-only comparison of expected UTC slots, Actions starts and published data."""
from concurrent.futures import ThreadPoolExecutor
import argparse
import base64
import json
import os
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[2]
API = "https://api.github.com/repos/Achi1984/meridian"
REPORTS = {
    "short-radar": "short-radar",
    "btc-compound-paper": "btc-compound-paper",
    "okx-fib-demo": "fib-demo",
}


def read(path, **params):
    url = API + path + "?" + urlencode(params)
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "meridian-audit"}
    if token := os.environ.get("MERIDIAN_AUDIT_TOKEN"):
        headers["Authorization"] = "Bearer " + token
    req = Request(url, headers=headers)
    with urlopen(req, timeout=20) as response:
        return json.load(response)


def iso(value):
    return value.isoformat(timespec="seconds").replace("+00:00", "Z")


def at(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def numbers(field, limit):
    if field == "*":
        return set(range(limit))
    if field.startswith("*/"):
        return set(range(0, limit, int(field[2:])))
    values = {int(n) for n in field.split(",")}
    if not all(0 <= n < limit for n in values):
        raise ValueError("invalid schedule range")
    return values


def expected(name, start, end):
    source = (ROOT / ".github/workflows" / (name + ".yml")).read_text()
    expr, = re.findall(r"""^\s*-\s+cron:\s*['"]([^'"]+)['"]""", source, re.M)
    minute, hour, day, month, weekday = expr.split()
    if (day, month, weekday) != ("*", "*", "*"):
        raise ValueError("unsupported calendar schedule")
    minutes, hours = numbers(minute, 60), numbers(hour, 24)
    value = start.replace(second=0, microsecond=0)
    while value < end:
        if value >= start and value.hour in hours and value.minute in minutes:
            yield value
        value += timedelta(minutes=1)


STRATEGY_STEPS = {
    "short-radar": "Observe consecutive quarter-hour closes and publish each sample",
    "btc-compound-paper": "Advance and publish both paired accounts",
    "okx-fib-demo": "Scan four timeframes and reconcile demo receipts",
}


def seconds_between(start, end):
    if not start or not end:
        return None
    seconds = (at(end)-at(start)).total_seconds()
    return seconds if seconds >= 0 else None


def original_schedule(name, run):
    if run["event"] != "schedule":
        return run
    attempt = f"/actions/runs/{run['id']}/attempts/1"
    run = dict(run)
    try:
        if run.get("run_attempt", 1) > 1:
            original = read(attempt)
            for key in ("status", "conclusion", "run_started_at"):
                run[key] = original[key]
    except (OSError, ValueError, KeyError) as exc:
        run.update(status="unknown", conclusion=None, run_started_at=None, timingError=str(exc))
        return run
    try:
        jobs = read(attempt+"/jobs", per_page=100)["jobs"]
        matches = [(job, step) for job in jobs for step in job.get("steps", [])
                   if step["name"] == STRATEGY_STEPS[name]]
        if len(matches) == 1:
            job, step = matches[0]
            run["jobStart"] = job.get("started_at")
            run["strategySeconds"] = (seconds_between(step.get("started_at"), step.get("completed_at"))
                                      if step.get("conclusion") not in ("skipped", "cancelled") else None)
    except (OSError, ValueError, KeyError) as exc:
        run["timingError"] = str(exc)
    return run


def classify(slots, runs):
    # GitHub does not expose the intended cron tick. Group by creation window.
    rows = [{"slot": iso(slot), "runs": []} for slot in slots]
    others = {}
    for run in runs:
        event = run["event"]
        if event != "schedule":
            others[event] = others.get(event, 0) + 1
            continue
        created = at(run["created_at"])
        idx = next((i for i in range(len(slots)-1, -1, -1) if slots[i] <= created), None)
        if idx is None:
            continue
        started = run.get("run_started_at")
        rows[idx]["runs"].append({"id": run["id"], "start": started, "createdAt":run["created_at"],
                                  "estimatedTriggerSeconds":seconds_between(iso(slots[idx]), run["created_at"]),
                                  "jobStart":run.get("jobStart"),
                                  "jobWaitSeconds":seconds_between(run["created_at"],run.get("jobStart")),
                                  "strategySeconds":run.get("strategySeconds"), "timingError":run.get("timingError"),
                                  "minutesAfterSlot": round((at(started)-slots[idx]).total_seconds()/60, 1) if started else None,
                                  "status": run["conclusion"] or run["status"]})
    return {"expected": len(rows), "withSuccessfulSchedule": sum(any(r["status"]=="success" for r in slot["runs"]) for slot in rows),
            "withoutSchedule": sum(not slot["runs"] for slot in rows), "otherEvents": others, "slots": rows}


def report_window(as_of, start, end):
    stamp = datetime.fromtimestamp(as_of/1000, timezone.utc) if isinstance(as_of, (float,int)) else at(as_of)
    if stamp < start:
        return "before"
    return "within" if stamp < end else "after"


def observed_entry_expiries(trades, start, end):
    # Count each signal on its first recorded expiry, including across audit windows.
    observed = {}
    for trade in trades:
        key = (trade["frame"], trade["bar"])
        for event in trade.get("decisions", []):
            if event.get("reason") == "Einstiegsfenster abgelaufen":
                stamp = event["reportedAt"]
                observed[key] = min(stamp, observed.get(key, stamp))
    return [{"frame": frame, "bar": bar, "firstReportedAt": stamp}
            for (frame, bar), stamp in sorted(observed.items(), key=lambda item: item[1])
            if report_window(stamp, start, end) == "within"]


def measured_slots(rows, previous_runs, runs):
    # A main-branch run proves existence by its creation time. Earlier deployment is possible.
    evidence = [r for r in [*previous_runs, *runs] if r["event"] in ("schedule", "push", "workflow_dispatch")]
    first = min(evidence, key=lambda r: at(r["created_at"]), default=None)
    first_at = at(first["created_at"]) if first else None
    measured = []
    for row in rows:
        # A delayed first schedule still proves a launch for the slot it was assigned to.
        row["operatingEvidence"] = bool(row["runs"]) or (first_at is not None and at(row["slot"]) >= first_at)
        if row["operatingEvidence"]:
            measured.append(row)
    return {"evidenceRun": {"id": first["id"], "createdAt": first["created_at"]} if first else None,
            "expected": len(measured), "beforeEvidence": len(rows) - len(measured),
            "withoutSchedule": sum(not row["runs"] for row in measured)}


def inspect(name, start, end):
    path = "/actions/workflows/" + name + ".yml/runs"
    runs = []
    page = 1
    while True:
        batch = read(path, branch="main", created=iso(start)+".."+iso(end), per_page=100, page=page)["workflow_runs"]
        runs.extend(r for r in batch if start <= at(r["created_at"]) < end)
        if len(batch) < 100:
            break
        page += 1
    with ThreadPoolExecutor(max_workers=4) as workers:
        runs = list(workers.map(lambda run: original_schedule(name, run), runs))
    summary = classify(list(expected(name, start, end)), runs)
    # A single prior main push suffices; if absent, also check dispatch and scheduled history.
    previous = []
    for event in ("push", "workflow_dispatch", "schedule"):
        previous = read(path, branch="main", event=event, created="<"+iso(start), per_page=1)["workflow_runs"]
        if previous:
            break
    summary["observedOperation"] = measured_slots(summary["slots"], previous, runs)
    blob = read("/contents/" + REPORTS[name] + ".json", ref="paper-dashboard-data")
    if blob.get("encoding") == "none":
        blob = read("/git/blobs/" + blob["sha"])
    data = json.loads(base64.b64decode(blob["content"]))
    summary["latestReport"] = {"asOf": data["asOf"], "blob": blob["sha"],
                             "relativeToWindow": report_window(data["asOf"], start, end)}
    if name == "okx-fib-demo":
        summary["observedEntryExpiries"] = observed_entry_expiries(data["paper"], start, end)
        summary["latestReport"]["frames"] = {k: {f:v.get(f) for f in ("bar","signal","decision")} for k,v in data["frames"].items()}
    elif name == "btc-compound-paper":
        summary["latestReport"]["nextBar"] = data["cursor"]
        summary["latestReport"]["decisions"] = {k:v.get("decision") for k,v in data["bots"].items()}
    elif name == "short-radar":
        primary = data["marketTrend"]["daytrader"]
        summary["latestReport"]["closedTrades"] = primary.get("closedCount")
        summary["latestReport"]["signal"] = primary.get("signal")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--end", help="UTC window end, e.g. 2026-11-29T19:30:00Z")
    args = parser.parse_args()
    end = at(args.end) if args.end else datetime.now(timezone.utc).replace(second=0,microsecond=0)
    if end.utcoffset() != timedelta(0):
        parser.error("end must include UTC offset zero")
    start = end - timedelta(days=1)
    results = {}
    for name in REPORTS:
        try:
            results[name] = inspect(name, start, end)
        except (OSError, ValueError, KeyError) as exc:
            results[name] = {"error": str(exc)}
    print(json.dumps({"start":iso(start),"end":iso(end),"workflows":results},indent=2))
    raise SystemExit(int(any("error" in result for result in results.values())))
