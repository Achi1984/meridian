"""Read-only MA01 / MA06 audit of the published M15.94 snapshot (#2520)."""
import csv
import hashlib
import io
import sys
from collections import Counter
from datetime import date
from decimal import Decimal as D
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1] / "m1594"
REF = "7023921a4938f1495f467d9afefe7dea2a2a074f"
HASHES = {
    "ledger_70": "aa282a6a884d6270fc8fe8b51b17f310dc83f63c610a659514f315dd8105a12d",
    "ledger_71": "ec6ad0e196e306d085f60dd7566eb746e7089852f32e421ca01819af99861c2a",
    "results": "11bad352563597a97502f36e78a6b716ee57b27f17413f4d38886a89060fa6bd",
    "signals": "b455e8a69ce3cbbb4705e48bb59fd39a9f8e63fc550f563a55e22ce747861f2f",
}


def require(ok, label):
    if not ok:
        raise ValueError(label)


def read():
    data = {}
    for name, digest in HASHES.items():
        raw = (ROOT / (name + ".csv")).read_bytes()
        require(hashlib.sha256(raw).hexdigest() == digest, "snapshot: " + name)
        data[name] = list(csv.DictReader(io.StringIO(raw.decode())))
    return data


def key(r):
    day = date.fromisoformat(r["day"])
    require(2021 <= day.year <= 2025, "outside sample")
    return day, r["coin"], r["age"], r["side"]


def number(r, name):
    x = D(r[name])
    require(x.is_finite(), name)
    return x


def reconcile(signals, rows):
    require(Counter(r["status"] for r in signals) ==
            dict(signal=196, volume_filter=108, missing_price=4), "coverage")
    require(len({key(r)[:3] for r in signals}) == len(signals), "duplicate event")
    requested = sorted((s for s in signals if s["status"] == "signal"),
                       key=lambda s: (s["day"], -number(s, "volume"), s["coin"]))
    ledger = {key(r): r for r in rows}
    require(len(ledger) == len(rows), "duplicate trade")
    active, skipped = {}, []
    for s in requested:
        k = key(s)
        day, coin, age, side = k
        t = day.toordinal() * 24
        active = {c: end for c, end in active.items() if end > t}
        if len(active) == 4 or coin in active:
            require(k not in ledger, "capacity exceeded")
            skipped.append((k, sorted(active)))
            continue
        require(k in ledger, "missing trade: " + str(k))
        r = ledger.pop(k)
        require(int(r["slots"]) == len(active) + 1 and number(r, "size") == 250, "size/slots")
        h = int(r["hour"])
        require((r["reason"] == "stop" and 0 <= h < 120) or
                (r["reason"] == "expiry" and h == 120), "exit")
        # A stop's closing mark occurs at the next hourly boundary.
        active[coin] = t + h + int(r["reason"] == "stop")
        funding = {"-1": D("1.02"), "1": D("2.39")}[side]
        require(number(r, "funding") == funding and number(r, "fees") >= 0, "cost")
        expected = number(r, "price") + number(r, "credit") - number(r, "fees") - funding
        require(abs(expected - number(r, "net")) <= D("0.000002"), "net")
    require(not ledger, "unmatched trade")
    return skipped


def bounds(rows, values):
    weeks = np.array([(key(r)[0].toordinal() - 1) // 7 for r in rows])
    weeks -= weeks.min()
    n = int(weeks.max()) + 1
    if n < 8:
        return None
    # Draw four-week circular blocks, counting empty calendar weeks too.
    count = np.bincount(weeks)
    totals = np.bincount(weeks, weights=list(map(float, values)))
    starts = np.random.default_rng(1594).integers(n, size=(5000, (n + 3) // 4))
    indices = np.repeat(starts, 4, axis=1)[:, :n]
    indices = (indices + np.arange(n) % 4) % n
    sizes = count[indices].sum(axis=1)
    empty = int((sizes == 0).sum())
    return (*np.percentile(totals[indices].sum(axis=1) / np.maximum(sizes, 1), [5, 95]), empty)


def check(case, rows, flat=None):
    vals = [number(r, "net") + (number(r, "funding") - flat if flat is not None else 0)
            for r in rows]
    n = len(vals)
    require(n == int(case["n"]) and n > 0, "count")
    total = sum(vals)
    best = sorted((v for v in vals if v > 0), reverse=True)[:(n + 19) // 20]
    checks = dict(net=total, mean=total/n, ex_pct=total-sum(best),
                  win=D(100)*sum(v > 0 for v in vals)/n,
                  sd=(sum((v-total/n)**2 for v in vals)/(n-1)).sqrt())
    interval = bounds(rows, vals)
    empty = "" if interval is None else interval[2]
    if interval is None:
        require(not case["low90"] and not case["high90"], "short interval")
    else:
        checks.update(low90=D(str(interval[0])), high90=D(str(interval[1])))
    for field, value in checks.items():
        tolerance = D("0.00005") + D("0.0000005") * (n if field in ("net", "ex_pct") else 2)
        require(abs(number(case, field) - value) <= tolerance, case["case"] + ": " + field)


    return empty


def audit(data):
    a, b = data["ledger_71"], data["ledger_70"]
    for book in (a, b):
        skipped = reconcile(data["signals"], book)
        require(len(skipped) == 1, "skips")
        print(skipped, file=sys.stderr)
    cases = {"M15.71 HAUPTTEST": (a, None), "M15.70": (b, None),
             "M15.71 Funding 5 USDT": (a, D(5)), "M15.71 ohne Fundingabzug": (a, D(0))}
    for year in range(2021, 2026):
        cases[f"M15.71 {year}"] = ([r for r in a if key(r)[0].year == year], None)
    cases["M15.71 nur Tag 7"] = ([r for r in a if r["age"] == "7"], None)
    for side, label in [("-1", "Short"), ("1", "Long")]:
        cases["M15.71 nur Tag 30 " + label] = (
            [r for r in a if r["age"] == "30" and r["side"] == side], None)
    # A subset that frees a slot may admit a previously skipped signal.
    pending = {"M15.71 Umsatz ab 1 Mio.", "M15.71 doppelte Kosten",
               "M15.70 doppelte Kosten", "M15.71 50 bp je Stopp"}
    require(Counter(r["case"] for r in data["results"]) ==
            Counter(set(cases) | pending), "case inventory")
    out = []
    for row in data["results"]:
        name = row["case"]
        empty = ""
        if name in cases:
            empty = check(row, *cases[name])
        out.append(dict(source=REF, plan=2520, family="M15.94", **row, empty_draws=empty,
                        role="primary" if name == "M15.71 HAUPTTEST" else "diagnostic",
                        audit="summary_except_dd" if name in cases else "inventory_only"))
    return out


if __name__ == "__main__":
    report = audit(read())
    writer = csv.DictWriter(sys.stdout, fieldnames=report[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(report)
