"""X1 cross-sectional relative strength, market neutral; pre-registered in #2105 (17.12.2026). Paper research only.

Every Monday at the open: rank by 28-day return up to Sunday's close; long best 3, short worst 3, 1/6 of
capital each (gross 1.0). Only coins with complete data trade. Costs 12 bps per side on actual turnover.
Funding included (long pays, short receives).
"""
import datetime as dt
import json

from d2_funding import load

UNIVERSE = ["BTC", "ETH", "BNB", "SOL", "XRP", "DOGE", "ADA", "AVAX", "LINK", "DOT", "LTC", "BCH", "TRX",
            "ATOM", "NEAR", "FIL", "ETC", "UNI", "XLM", "AAVE"]
SIDE_COST = (1 + 10 + 1) / 1e4
LOOK, K = 28, 3


def build():
    data = {}
    for c in UNIVERSE:
        data[c] = {b[0]: b for b in load(c + "USDT")}
    days = sorted(set().union(*[set(d) for d in data.values()]))
    return data, days


def run(data, days, cost_mult=1.0):
    weights, weekly, cur, prev_w = {}, [], 0.0, {}
    for i, d in enumerate(days):
        day = dt.datetime.utcfromtimestamp(d / 1000).date()
        if day.weekday() == 0 and i > LOOK:
            ys, yo = days[i - 1], days[i - 1 - LOOK]
            scores = {c: v[ys][4] / v[yo][4] - 1 for c, v in data.items() if ys in v and yo in v and d in v}
            if len(scores) >= 2 * K:
                if prev_w or cur:
                    weekly.append(cur)
                cur = 0.0
                ranked = sorted(scores, key=scores.get)
                new = {c: -1 / (2 * K) for c in ranked[:K]}
                new.update({c: 1 / (2 * K) for c in ranked[-K:]})
                turn = sum(abs(new.get(c, 0) - prev_w.get(c, 0)) for c in set(new) | set(prev_w))
                cur -= turn * SIDE_COST * cost_mult
                prev_w = weights = new
        for c, w in weights.items():
            b = data[c].get(d)
            if not b:
                continue
            o, cl, f = b[1], b[4], b[5]
            # daily return open->close on Mondays (entry at open), else close->close
            prev = data[c].get(days[i - 1]) if i else None
            base = o if day.weekday() == 0 or not prev else prev[4]
            cur += w * (cl / base - 1) - w * f
    if prev_w:
        weekly.append(cur)
    return weekly


def stats(w):
    gp, gl = sum(x for x in w if x > 0), -sum(x for x in w if x < 0)
    eq = 1.0
    for x in w:
        eq *= 1 + x
    return {"weeks": len(w), "ret_pct": round((eq - 1) * 100, 2), "pf": round(gp / gl, 2) if gl else None}


def main():
    data, days = build()
    w = run(data, days)
    cut = int(len(w) * 0.7)
    t1, t2, x2 = stats(w[:cut]), stats(w[cut:]), stats(run(data, days, cost_mult=2.0))
    ok = (t1["ret_pct"] > 0 and (t1["pf"] or 0) >= 1.1 and t2["ret_pct"] > 0 and (t2["pf"] or 0) >= 1.2
          and x2["ret_pct"] >= 0 and t1["weeks"] >= 30 and t2["weeks"] >= 30)
    res = {"T1": t1, "T2": t2, "cost2_all": x2, "all": stats(w), "gate": ok}
    print(json.dumps(res, indent=1))
    with open("summary.md", "a") as f:
        f.write("\n### X1 Relative Stärke (vorregistriert #2105)\n\n```\n" + json.dumps(res, indent=1) + "\n```\n")


if __name__ == "__main__":
    main()
