"""Meridian own backtester (paper research only, no trading).

Data: Binance USDT-M perpetual 1h klines from data.binance.vision.
Strategy T3: long at open of 21:00 UTC hour, exit at close of 22:00 UTC hour.
Gate per issue #2105 pre-registration.
"""
import csv
import datetime as dt
import io
import json
import sys
import urllib.request
import zipfile

COINS = ["BTC", "ETH", "SOL", "XRP", "DOGE", "AVAX", "BNB", "ADA"]
START, END = (2021, 1), (2026, 11)
COST_SIDE_BPS = 1 + 10 + 1  # spread / commission / slippage per side
BASE = "https://data.binance.vision/data/futures/um/monthly/klines/{s}/1h/{s}-1h-{y}-{m:02d}.zip"


def months():
    y, m = START
    while (y, m) <= END:
        yield y, m
        m += 1
        if m == 13:
            y, m = y + 1, 1


def load(sym):
    rows = {}
    for y, m in months():
        url = BASE.format(s=sym, y=y, m=m)
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                z = zipfile.ZipFile(io.BytesIO(r.read()))
        except Exception as e:  # missing month (pre-listing) or network
            print(f"skip {url}: {e}", file=sys.stderr)
            continue
        for name in z.namelist():
            for row in csv.reader(io.TextIOWrapper(z.open(name))):
                if not row or not row[0].isdigit():
                    continue
                t = int(row[0])
                if t > 10**14:  # microseconds in newer files
                    t //= 1000
                rows[t] = (float(row[1]), float(row[4]))
    return dict(sorted(rows.items()))


def trades(k):
    out = []
    for t, (o, _) in k.items():
        d = dt.datetime.fromtimestamp(t / 1000, dt.timezone.utc)
        if d.hour != 21:
            continue
        t_exit = t + 3600 * 1000
        if t_exit not in k:
            continue
        out.append((d.date().isoformat(), o, k[t_exit][1]))
    return out


def stats(tr, cost_mult):
    c = 2 * COST_SIDE_BPS * cost_mult / 1e4
    rets = [(x / e - 1) - c for _, e, x in tr]
    gp = sum(r for r in rets if r > 0)
    gl = -sum(r for r in rets if r < 0)
    eq = 1.0
    for r in rets:
        eq *= 1 + r
    return {
        "n": len(rets),
        "ret": round((eq - 1) * 100, 2),
        "pf": round(gp / gl, 3) if gl else None,
        "win": round(100 * sum(r > 0 for r in rets) / max(len(rets), 1), 1),
        "avg_bps": round(1e4 * sum(rets) / max(len(rets), 1), 2),
    }


def main():
    res = {}
    for c in COINS:
        tr = trades(load(c + "USDT"))
        if not tr:
            res[c] = {"pass": False, "error": "no data"}
            continue
        cut = int(len(tr) * 0.7)
        t1, t2 = tr[:cut], tr[cut:]
        s1, s2 = stats(t1, 1), stats(t2, 1)
        sx2, s0 = stats(tr, 2), stats(tr, 0)
        ok = (
            s1["ret"] > 0 and (s1["pf"] or 0) >= 1.1
            and s2["ret"] > 0 and (s2["pf"] or 0) >= 1.2
            and sx2["ret"] >= 0 and len(tr) >= 30
        )
        res[c] = {"from": tr[0][0], "split": t2[0][0], "T1": s1, "T2": s2,
                  "cost2x": sx2, "gross": s0, "pass": ok}
    passes = sum(v["pass"] for v in res.values())
    res["_verdict"] = {"passes": passes, "of": len(COINS), "passed": passes >= 6}
    print(json.dumps(res, indent=1))
    lines = [
        "| Coin | ab | Split | T1 Ret/PF | T2 Ret/PF | Kosten x2 | ohne Kosten (avg bps) | Gate |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for c in COINS:
        v = res[c]
        if "error" in v:
            lines.append(f"| {c} | - | - | - | - | - | - | FAIL (no data) |")
            continue
        lines.append(
            f"| {c} | {v['from']} | {v['split']} | {v['T1']['ret']}% / {v['T1']['pf']} | "
            f"{v['T2']['ret']}% / {v['T2']['pf']} | {v['cost2x']['ret']}% | "
            f"{v['gross']['ret']}% ({v['gross']['avg_bps']}) | {'PASS' if v['pass'] else 'FAIL'} |"
        )
    lines.append(f"\n**Verdikt:** {passes}/{len(COINS)} -> {'BESTANDEN' if passes >= 6 else 'NICHT BESTANDEN'}")
    with open("summary.md", "w") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
