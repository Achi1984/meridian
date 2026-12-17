"""C1 funding carry (spot long + perp short), pre-registered in #2105 (17.12.2026). Paper research only.

Simplification: basis drift between spot and perp is not modelled. Signal: 7-day mean funding
annualised; enter next day when > 10 % p.a., exit next day when < 3 % p.a. Costs 2 legs x 12 bps per
entry and per exit. Capital = 1.5 x notional (spot + 50 % perp margin).
"""
import json
import statistics

from d2_funding import load

COINS = ["BTC", "ETH", "SOL", "XRP", "DOGE", "AVAX"]
LEG = (1 + 10 + 1) / 1e4
ENTER, EXIT, CAP = 0.10, 0.03, 1.5


def run(bars, cost_mult=1.0):
    """bars: (day, o, h, l, c, funding_sum_of_day). Returns per-notional pnl, episodes, days."""
    on, pnl, eps, cur, pending = False, 0.0, [], 0.0, None
    for i, b in enumerate(bars):
        if pending is not None:
            on = pending
            c = 2 * LEG * cost_mult
            pnl -= c
            cur -= c
            if not on:
                eps.append(cur)
                cur = 0.0
            pending = None
        if on:
            pnl += b[5]
            cur += b[5]
        if i >= 6:
            ann = statistics.mean(x[5] for x in bars[i - 6:i + 1]) * 365
            if not on and ann > ENTER:
                pending = True
            elif on and ann < EXIT:
                pending = False
    if on:
        eps.append(cur)
    return pnl, eps, len(bars)


def seg(bars, **kw):
    pnl, eps, days = run(bars, **kw)
    gp, gl = sum(e for e in eps if e > 0), -sum(e for e in eps if e < 0)
    years = days / 365
    return {"ret_cap_pct": round(100 * pnl / CAP, 2), "ann_cap_pct": round(100 * pnl / CAP / years, 2),
            "entries": len(eps), "pf": round(gp / gl, 2) if gl else None}


def main():
    out, t2 = {}, []
    lines = ["\n### C1 Funding-Carry (vorregistriert #2105)\n",
             "| Coin | T1 % Kapital (p.a.) | T2 % Kapital (p.a.) | Kosten×2 % | Einstiege | PF | Gate |", "|---|---|---|---|---|---|---|"]
    passed = 0
    for c in COINS:
        bars = load(c + "USDT")
        cut = int(len(bars) * 0.7)
        r1, r2 = seg(bars[:cut]), seg(bars[cut - 7:])
        x2, al = seg(bars, cost_mult=2.0), seg(bars)
        ok = (r1["ret_cap_pct"] > 0 and r2["ret_cap_pct"] > 0 and x2["ret_cap_pct"] >= 0
              and al["entries"] >= 10 and (al["pf"] or 0) >= 1.2)
        passed += ok
        t2.append(r2["ann_cap_pct"])
        out[c] = {"T1": r1, "T2": r2, "cost2": x2, "all": al, "gate": ok}
        lines.append(f"| {c} | {r1['ret_cap_pct']} ({r1['ann_cap_pct']}) | {r2['ret_cap_pct']} ({r2['ann_cap_pct']}) | "
                     f"{x2['ret_cap_pct']} | {al['entries']} | {al['pf']} | {'✅' if ok else '❌'} |")
    med = statistics.median(t2)
    out["summary"] = {"passed": passed, "t2_median_ann_cap_pct": med, "adopt": passed >= 4 and med >= 5}
    lines.append(f"\n{passed}/6 bestanden · T2-Median {med:.2f} % p.a. aufs Kapital · "
                 f"{'ÜBERNEHMEN' if out['summary']['adopt'] else 'NICHT übernehmen'}")
    print(json.dumps(out, indent=1))
    with open("summary.md", "a") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
