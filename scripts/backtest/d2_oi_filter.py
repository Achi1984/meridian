"""D2-OI: Donchian 20/10 entries only when open interest rose over 7 days.

Pre-registered in issue #2105 (comment 7747059194). Paper research only.
Data: Binance USDT-M daily klines + daily metrics files (5-min sum_open_interest).
Compares filtered vs unfiltered D2 on exactly the same period.
"""
import csv
import datetime as dt
import io
import json
import statistics
import sys
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor

from d2_funding import load, run

COINS = ["BTC", "ETH", "SOL", "XRP", "DOGE", "AVAX"]
MET = "https://data.binance.vision/data/futures/um/daily/metrics/{s}/{s}-metrics-{d}.zip"
FIRST, LAST = dt.date(2021, 12, 1), dt.date(2026, 11, 30)
LOOKBACK = 7


def fetch_day(sym, day):
    url = MET.format(s=sym, d=day.isoformat())
    for _ in range(3):
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                z = zipfile.ZipFile(io.BytesIO(r.read()))
            break
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return day, None
        except Exception:
            continue
    else:
        return day, None
    last = None
    for name in z.namelist():
        rows = csv.DictReader(io.TextIOWrapper(z.open(name)))
        for row in rows:
            v = row.get("sum_open_interest")
            if v not in (None, ""):
                last = float(v)
    return day, last


def load_oi(sym):
    days = [FIRST + dt.timedelta(n) for n in range((LAST - FIRST).days + 1)]
    with ThreadPoolExecutor(24) as ex:
        res = dict(ex.map(lambda d: fetch_day(sym, d), days))
    oi = {d: v for d, v in res.items() if v is not None}
    print(f"{sym}: OI days {len(oi)} of {len(days)}", file=sys.stderr)
    return oi


def stats(tr, eq):
    gp = sum(t["r"] for t in tr if t["r"] > 0)
    gl = -sum(t["r"] for t in tr if t["r"] < 0)
    return {"n": len(tr), "ret": round((eq - 1) * 100, 2), "pf": round(gp / gl, 2) if gl else None}


def evaluate(bars, allow):
    cut = int(len(bars) * 0.7)
    out = {}
    for name, a, b, cm in (("T1", 0, cut, 1), ("T2", cut - 21, len(bars), 1), ("x2", 0, len(bars), 2)):
        eq, tr = run(bars[a:b], with_funding=True, cost_mult=cm, allow=allow)
        out[name] = stats(tr, eq)
    n_all = run(bars, with_funding=True, allow=allow)[1]
    t1, t2, x2 = out["T1"], out["T2"], out["x2"]
    out["pass"] = (t1["ret"] > 0 and (t1["pf"] or 0) >= 1.1 and t2["ret"] > 0 and (t2["pf"] or 0) >= 1.2
                   and x2["ret"] >= 0 and len(n_all) >= 30)
    out["split"] = dt.datetime.fromtimestamp(bars[cut][0] / 1000, dt.timezone.utc).date().isoformat()
    return out


def main():
    res = {}
    for c in COINS:
        sym = c + "USDT"
        oi = load_oi(sym)
        if not oi:
            res[c] = {"error": "no OI data"}
            continue
        start = min(oi)
        bars = [b for b in load(sym)
                if dt.datetime.fromtimestamp(b[0] / 1000, dt.timezone.utc).date() >= start - dt.timedelta(40)]

        def allow(ms, side, oi=oi):
            d = dt.datetime.fromtimestamp(ms / 1000, dt.timezone.utc).date()
            now, before = oi.get(d), oi.get(d - dt.timedelta(LOOKBACK))
            return now is not None and before is not None and now > before

        res[c] = {"from": start.isoformat(), "filtered": evaluate(bars, allow), "base": evaluate(bars, None)}
    ok = [v for v in res.values() if "error" not in v]
    passes = sum(v["filtered"]["pass"] for v in ok)
    med_f = statistics.median(v["filtered"]["T2"]["ret"] for v in ok) if ok else None
    med_b = statistics.median(v["base"]["T2"]["ret"] for v in ok) if ok else None
    verdict = passes >= 4 and med_f is not None and med_f > med_b
    res["_verdict"] = {"passes": passes, "medianT2_filtered": med_f, "medianT2_base": med_b, "passed": verdict}
    print(json.dumps(res, indent=1))
    lines = ["\n### D2-OI-Filter (Open Interest > 7 Tage zuvor)\n",
             "| Coin | ab | Split | T1 gefiltert (Ret/PF/n) | T2 gefiltert | Kosten x2 | T2 ohne Filter | Gate |",
             "|---|---|---|---|---|---|---|---|"]
    for c in COINS:
        v = res[c]
        if "error" in v:
            lines.append(f"| {c} | - | - | - | - | - | - | FAIL (keine OI-Daten) |")
            continue
        f, b = v["filtered"], v["base"]
        lines.append(f"| {c} | {v['from']} | {f['split']} | {f['T1']['ret']}% / {f['T1']['pf']} / {f['T1']['n']} | "
                     f"{f['T2']['ret']}% / {f['T2']['pf']} / {f['T2']['n']} | {f['x2']['ret']}% | "
                     f"{b['T2']['ret']}% / {b['T2']['pf']} | {'PASS' if f['pass'] else 'FAIL'} |")
    lines.append(f"\n**Verdikt:** {passes}/6 Gate, T2-Median gefiltert {med_f}% vs. ohne Filter {med_b}% -> "
                 f"{'BESTANDEN' if verdict else 'NICHT BESTANDEN'}")
    with open("summary.md", "a") as fh:
        fh.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
