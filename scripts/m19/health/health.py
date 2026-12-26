"""M19.05. Offline snapshots only. No imports from production."""
import argparse
import json
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

UTC = timezone.utc
LIMIT = datetime(2027, 1, 1, tzinfo=ZoneInfo("Europe/Vienna")).astimezone(UTC)


def before_limit(t):
    if t.utcoffset() is None or t >= LIMIT:
        raise ValueError("Zeitzone fehlt oder 2027 gesperrt")
    return t.astimezone(UTC)


def stamp(s):
    return before_limit(datetime.fromisoformat(s))


def age(now, at):
    seconds = (before_limit(now) - before_limit(at)).total_seconds()
    if seconds < 0:
        raise ValueError("Zeitpunkt liegt in der Zukunft")
    return round(seconds, 3)


def osiris(events, now):
    """events: list of successful/failed attempts, oldest first."""
    attempts = [(stamp(x["at"]), x) for x in events]
    if not attempts:
        return {"heartbeat": "unknown", "restart": "unknown"}
    if any(left[0] >= right[0] for left, right in zip(attempts, attempts[1:])):
        raise ValueError("Ungeordnete oder doppelte Versuche")
    age(now, attempts[-1][0])
    success = [(t, x) for t, x in attempts if x["status"] == 200 and 0 < x["valid"] <= 30]
    procs = {x.get("instance") for _, x in success if x.get("instance")}
    elapsed = age(now, success[-1][0]) if success else None
    return {"last_success_age_s": elapsed,
            "heartbeat": "recent" if elapsed is not None and elapsed <= 2400 else "missing_or_stale",
            "restart": "multiple_instances_seen" if len(procs) >= 2 else "unknown",
            "last_status": attempts[-1][1]["status"],
            "last_valid": attempts[-1][1]["valid"],
            "gaps_over_40_min": sum(b[0]-a[0] > timedelta(minutes=40)
                                    for a, b in zip(success, success[1:]))}


def northflank(data, now):
    probes = data["history"]
    times = [stamp(x["at"]) for x in probes]
    if not times or times != sorted(set(times)) or times[-1] != stamp(data["asOf"]):
        raise ValueError("Fehlende oder widersprüchliche Proben")
    return {"age_s": age(now, times[-1]), "samples": len(times),
            "failed": sum(x["ok"] is not True for x in probes),
            "uptime_drops_at": [b["at"] for a, b in zip(probes, probes[1:])
                                if b["uptimeSec"] < a["uptimeSec"]],
            "last_deploy": probes[-1]["deploymentSha"]}


def check(spot, v12, now, events=()):
    observed = stamp(spot["observedAt"])
    cov = spot["coverage"]
    rows = spot["assets"]
    ranks = Counter(x["rank"] for x in rows)
    current = 0
    for x in rows:
        if x.get("observedAt"):
            delay = age(observed, stamp(x["observedAt"]))
            current += x.get("fresh") is True and delay <= 1800
    sc = v12["scanner"]
    at = stamp(v12["as_of"])
    source = datetime.fromtimestamp(sc["source_ms"]/1000, UTC)
    return {
        "checked_utc": before_limit(now).isoformat(),
        "spot": {"age_s": age(now, observed), "coverage": cov["status"],
                 "missing_ranks": sorted(set(range(1, 1001))-ranks.keys()),
                 "repeated_ranks": sum(n > 1 for n in ranks.values()),
                 "fresh_at_capture": current, "other": len(rows)-current,
                 "unresolved": dict(Counter(cov["alternatePrices"]["unresolved"].values())),
                 "sources_http": {k: v["http"] for k, v in
                                  cov["observationCollection"]["diagnostics"]["sources"].items()
                                  if v["http"]}},
        "v12": {"age_s": age(now, at), "source_lag_s": age(at, source),
                **{k: sc[k] for k in ("ranked", "fresh", "stale", "attempted", "complete")}},
        "osiris": osiris(events, now)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("spot", type=Path)
    parser.add_argument("v12", type=Path)
    parser.add_argument("--northflank", type=Path)
    parser.add_argument("--events", type=Path)
    parser.add_argument("--as-of")
    args = parser.parse_args()
    clock = before_limit(datetime.now(UTC))
    now = stamp(args.as_of) if args.as_of else clock
    age(clock, now)
    def read(path):
        before_limit(datetime.now(UTC))
        return json.loads(path.read_text(encoding="utf-8"))
    report = check(read(args.spot), read(args.v12), now,
                   read(args.events) if args.events else [])
    if args.northflank:
        report["northflank"] = northflank(read(args.northflank), now)
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
