"""TS77 kausale Gegenrechnung (#3303). Nur stdlib.

Eingabe: daily.csv.gz (date,RE134,RE81,era,cost,lag) aus #3292, Commit
ebcc356fabcc8023e0045d1e49bb78a7d7af654f, research/ts61/daily.csv.gz.
Aufruf: python3 counter_calc.py DAILY.csv.gz [--json]
"""
import csv
import gzip
import json
import math
import statistics
import sys
from datetime import date

MODELS = ("RE134", "RE81")
COSTS = {"base": 0.001, "stress": 0.002}
TARGET, WINDOW, FIRST = 0.05, 252, 253


def net_returns(values):
    """Rendite 0 = erster Wert/1000-1, danach Tagesrenditen."""
    out = [values[0] / 1000.0 - 1.0]
    out += [values[i] / values[i - 1] - 1.0 for i in range(1, len(values))]
    return out


def weight(rets, t):
    window = rets[t - 253:t - 1]  # t-253 .. t-2 inklusive = 252 Werte
    assert len(window) == WINDOW
    vol = statistics.stdev(window) * math.sqrt(252)
    return 1.0 if vol == 0 else min(1.0, TARGET / vol)


def run(dates, values, cost_rate):
    """Gibt (Endkapital, CAGR, Tage) zurueck; Start Kapital 1, davor Cash."""
    rets = net_returns(values)
    n = len(rets)
    if n <= FIRST:
        raise ValueError("zu wenige Daten")
    equity, prev_w = 1.0, 0.0
    for t in range(FIRST, n):
        w, r = weight(rets, t), rets[t]
        cost = cost_rate * abs(w - prev_w)
        growth = 1.0 + w * r - cost
        if t == n - 1:
            growth -= cost_rate * w * (1.0 + r)  # letzte Liquidation
        equity *= growth
        prev_w = w * (1.0 + r) / (1.0 + w * r - cost)
    d0, d1 = date.fromisoformat(dates[FIRST]), date.fromisoformat(dates[-1])
    days = (d1 - d0).days + 1
    cagr = equity ** (365.25 / days) - 1.0 if equity > 0 else -1.0
    return equity, cagr, days


def load(path):
    groups = {}
    with gzip.open(path, "rt", newline="") as f:
        for row in csv.DictReader(f):
            g = groups.setdefault((row["era"], row["cost"], row["lag"]), ([], {m: [] for m in MODELS}))
            g[0].append(row["date"])
            for m in MODELS:
                g[1][m].append(float(row[m]))
    return groups


def main(argv):
    groups = load(argv[1])
    res = []
    for key in sorted(groups):
        dates, vals = groups[key]
        row = {"era": key[0], "cost": key[1], "lag": key[2], "start": dates[FIRST], "ende": dates[-1]}
        for m in MODELS:
            eq, cagr, days = run(dates, vals[m], COSTS[key[1]])
            row[m] = {"equity": eq, "cagr": cagr}
        row["diff_cagr"] = row["RE134"]["cagr"] - row["RE81"]["cagr"]
        res.append(row)
    if "--json" in argv:
        print(json.dumps(res, indent=1))
    else:
        print("era cost lag | start ende | CAGR RE134 | CAGR RE81 | Diff")
        for r in res:
            print(f"{r['era']:5} {r['cost']:6} {r['lag']:>2} | {r['start']} {r['ende']} | "
                  f"{r['RE134']['cagr']:+.4%} | {r['RE81']['cagr']:+.4%} | {r['diff_cagr']:+.4%}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
