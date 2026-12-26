"""MQ08. Observational contrasts on frozen BTC journal entries."""
import csv
import hashlib
import itertools
import json
import math
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean, median
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent
VIENNA = ZoneInfo("Europe/Vienna")
CUTOFF = int(datetime(2027, 1, 1, tzinfo=VIENNA).timestamp() * 1000)
HOUR = 3600000
INPUT = "777b5c522e39f6e658c628e60607e91495475dfa587e637ebd3c22cfb038d8d0"
STOPS = "6064b28f71b2fc299ec00e4b30e1b0322afd6be1fc1dfc53dd3740ca4601110b"
FEATURES = ["weekend_utc", "gap_hours", "change_pct", "stop_distance_pct"]


def guard(*values):
    if datetime.now(VIENNA).year >= 2027 or any(
        type(t) is not int or not 0 < t < CUTOFF for t in values
    ):
        raise ValueError("locked date")


def read(path, digest):
    guard()
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError("source changed")
    return json.loads(raw)


def features(t, prior, stop):
    """Only model entry fields and strictly older records. No exit or label."""
    at = t["entryBar"]
    guard(at)
    dt = datetime.fromtimestamp(at / 1000, timezone.utc)
    row = dict(entry_utc=dt.isoformat(), weekend_utc=int(dt.weekday() >= 5),
               gap_hours=None, change_pct=None, stop_distance_pct=None)
    if prior:
        receipt = prior.get("entryObservedAt", prior.get("entryKnownBy"))
        guard(prior["entryBar"], receipt)
        if not prior["entryBar"] <= receipt < at:
            raise ValueError("previous entry unavailable")
        row.update(gap_hours=(at-prior["entryBar"])/HOUR,
                   change_pct=100*(t["entry"]/prior["entry"]-1))
    if stop:
        if (stop["entryBar"] != at or stop["entry"] != t["entry"]
                or stop["entryObservedAt"] != t.get("entryObservedAt")
                or not stop["initialStop"] > t["entry"]):
            raise ValueError("unmatched stop")
        row["stop_distance_pct"] = 100*(stop["initialStop"]/t["entry"]-1)
    return row


def contrast(rows, field):
    paired = [(r[field], r["net"] > 0) for r in rows if r[field] is not None]
    wins = [v for v, w in paired if w]
    losses = [v for v, w in paired if not w]
    k, n = len(wins), len(paired)
    if not 0 < k < n:
        raise ValueError("empty group")
    delta = mean(wins)-mean(losses)
    total = sum(wins)+sum(losses)
    exceed = 0
    for group in itertools.combinations([v for v, _ in paired], k):
        a = sum(group)
        exceed += abs(a/k-(total-a)/(n-k)) >= abs(delta)-1e-10
    return dict(feature=field, wins=k, losses=n-k, win_mean=mean(wins),
                loss_mean=mean(losses), gap=delta, permutations=math.comb(n,k),
                p=exceed/math.comb(n,k))


def holm(rows):
    running = 0
    for i, r in enumerate(sorted(rows, key=lambda a: a["p"])):
        running = max(running, (len(rows)-i)*r["p"])
        r["holm"] = min(1., running)


def write(name, rows):
    guard()
    with (ROOT/name).open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def run():
    trades = read(ROOT/"../../mq/input/update.json", INPUT)["short"]
    snap = read(ROOT/"stops.json", STOPS)
    guard(snap["asOf"])
    stops = {s["entryBar"]: s for s in snap["stops"]}
    if len(stops) != len(snap["stops"]) or len(trades) != 12:
        raise ValueError("unexpected cohort")
    rows = []
    previous = None
    for t in trades:
        at = t["entryBar"]
        observed = t.get("entryObservedAt")
        stamp = observed or t["entryKnownBy"]
        guard(at, stamp, t["exitBar"], t["exitObservedAt"], *t["unverifiedFundingHours"])
        if not (at <= t["exitBar"] <= t["exitObservedAt"] <= snap["asOf"]
                and at <= stamp <= t["exitObservedAt"]):
            raise ValueError("bad sequence")
        row = features(t, previous, stops.pop(at, None))
        row.update(lag_min=(stamp-at)/60000 if observed else None,
                   upper_bound_min=(stamp-at)/60000 if not observed else None,
                   funding_gap=bool(t["unverifiedFundingHours"]),
                   net=t["net"]["compound"], net_fixed=t["net"]["fixed"],
                   fee_stress=t["net"]["compound"]-t["fees"]["compound"])
        rows.append(row)
        previous = t
    if stops:
        raise ValueError("orphan stop")
    tests = []
    for sample, group in [("all", rows), ("verified", [r for r in rows if not r["funding_gap"]])]:
        tests.extend(dict(sample=sample, **contrast(group, f)) for f in FEATURES)
    holm(tests)
    write("entries.csv", rows)
    write("contrasts.csv", tests)
    lag = [r["lag_min"] for r in rows if r["lag_min"] is not None]
    print("lag minutes", len(lag), min(lag), median(lag), max(lag))
    for k in ["net", "net_fixed", "fee_stress"]:
        p = sorted([r[k] for r in rows], reverse=True)
        print(k, sum(p), sum(p[2:]), sum(p[3:]), sum(r[k] for r in rows if not r["funding_gap"]))


if __name__ == "__main__":
    run()
