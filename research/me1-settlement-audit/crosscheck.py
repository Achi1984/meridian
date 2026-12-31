"""Independent recomputation of ME1 from the written rules. Imports nothing from the bot or audit.py.
Usage: python3 crosscheck.py DATA_DIR results.json results_daily_K0.csv"""
import csv
import datetime as dt
import json
import sys
from collections import defaultdict

D, RES, DAILY = sys.argv[1:4]


def load(s):
    q = json.load(open(f"{D}/y_{s}.json"))["chart"]["result"][0]
    o, c, a = q["indicators"]["quote"][0]["open"], q["indicators"]["quote"][0]["close"], q["indicators"]["adjclose"][0]["adjclose"]
    # 13:00 UTC is before every US open, so the UTC date of the bar is the session date
    return {dt.datetime.fromtimestamp(t, dt.timezone.utc).date(): v for t, *v in zip(q["timestamp"], o, c, a)}


P = {s: load(s) for s in ("SPY", "IEF", "TLT")}
days = [d for d in sorted(P["IEF"]) if d in P["SPY"] and d in P["TLT"]]
ix = {d: i for i, d in enumerate(days)}
month = defaultdict(list)
for d in days:
    month[d.year, d.month].append(d)
OPEN_END = 1  # 31.12.2026 is still missing from December 2026
to_end = {d: len(m) - 1 - j + (OPEN_END if k == (2026, 12) else 0) for k, m in month.items() for j, d in enumerate(m)}


def tr(s, i):
    return P[s][days[i]][2] / P[s][days[i - 1]][2]


# 26 funds hold dollars, not weights; each trades back to 60/40 when its band is touched
funds = [[60.0, 40.0] for _ in range(26)]
th, ca, cal = {}, {}, [60.0, 40.0]
for i in range(1, len(days)):
    if days[i] < dt.date(2002, 7, 31):
        continue
    g, h = tr("SPY", i), tr("IEF", i)
    dev = []
    for n, f in enumerate(funds):
        f[0] *= g
        f[1] *= h
        tot = f[0] + f[1]
        dev.append(f[0] / tot - .6)
        if abs(dev[-1]) >= n / 1000:
            f[0], f[1] = .6 * tot, .4 * tot
    if days[i].month != days[i - 1].month:
        cal = [60.0, 40.0]
    cal = [cal[0] * g, cal[1] * h]
    th[i], ca[i] = sum(dev) / 26, cal[0] / sum(cal) - .6

pos = {}
for i in range(12, len(days)):
    d, s = days[i], i - 1                       # decided at the previous close
    part = min(1, max(-1, -th[s] / .015))
    if to_end[d] <= 4:
        k = -1 if ca[s] > 0 else 1 if ca[s] < 0 else 0
    elif d == month[d.year, d.month][0]:        # first session: sign four sessions before the signal close
        k = 1 if ca[s - 4] > 0 else -1 if ca[s - 4] < 0 else 0
    else:
        k = 0
    pos[i] = (part + k) / 2

mine = {}
for i in sorted(pos):
    if i - 1 not in pos:
        continue
    w, v = pos[i], pos[i - 1]
    turn = abs(w - v) * 2e-4
    day = {s: P[s][days[i]][1] / P[s][days[i]][0] for s in P}
    night = {s: tr(s, i) / day[s] for s in P}
    a = w * (tr("SPY", i) - tr("IEF", i)) - turn
    b = v * (night["SPY"] - night["IEF"]) + w * (day["SPY"] - day["IEF"]) - turn
    n = to_end[days[i]]
    t = tr("TLT", i) - 1 - .04 / 252 - 2e-4 * ((n == 4) + (n == 0)) if n <= 4 else 0.0
    mine[days[i].isoformat()] = (a, b, t)

worst, cnt = 0.0, 0
for r in csv.DictReader(open(DAILY)):
    d = r["day"][:10]
    if d >= "2003-01-01":
        worst = max(worst, *(abs(x - float(r[c])) for x, c in zip(mine[d], ("rebA", "rebB", "tlt"))))
        cnt += 1
print(f"days {cnt}, max abs daily difference {worst:.2e}")
assert worst < 1e-9

# K1 for book B, own cost arithmetic
bill = {}
for r in csv.reader(open(f"{D}/tb3.csv")):
    if r[1] not in ("", ".", "DTB3"):
        bill[dt.date.fromisoformat(r[0])] = float(r[1]) / 100
def rate(d):
    d -= dt.timedelta(days=1)
    while d not in bill:
        d -= dt.timedelta(days=1)
    return bill[d]
net = {}
for i in sorted(pos):
    d = days[i]
    if d.year < 2003:
        continue
    a, b, t = mine[d.isoformat()]
    v, gap, n = pos[i - 1], (d - days[i - 1]).days, to_end[d]
    b -= abs(pos[i] - v) * 1e-4                                   # IEF 2 instead of 1 bp
    b -= abs(v) * (.01 + (.003 if v < 0 else .0075)) * gap / 365
    if n <= 4:
        t += .04 / 252 - rate(d) * gap / 365
    net[d] = b + t
R = json.load(open(RES))["me1"]["K1"]
for g, lo, hi in (("T+3", (2003, 1), (2017, 8)), ("T+2", (2017, 9), (2024, 4)), ("T+1", (2024, 6), (2026, 11)), ("E", (2003, 1), (2026, 11))):
    m, e, top, dd = defaultdict(float), 1.0, 1.0, 0.0
    for d, x in net.items():
        if lo <= (d.year, d.month) <= hi:
            m[d.year, d.month] += x
            e *= 1 + x
            top = max(top, e)
            dd = min(dd, e / top - 1)
    v = list(m.values())
    got = (len(v), round(1200 * sum(v) / len(v), 2), round(sum(x for x in v if x > 0) / -sum(x for x in v if x < 0), 2), round(100 * dd, 1))
    ref = R[g]["B"]
    want = (ref["months"], ref["net_pa"], ref["pf_month"], ref["maxdd"])
    print(g, "B K1", got, want)
    assert all(abs(x - y) <= 0.011 for x, y in zip(got[:3], want[:3])) and abs(got[3] - want[3]) <= .11
print("OK")
