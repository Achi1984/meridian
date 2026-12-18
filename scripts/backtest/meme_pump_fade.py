"""P1 Meme-Pump-Fade (pre-registered in issue #2105, 18.12.2026). Paper research only.

Short meme perps after an overheated day, on Binance USDT-M daily data with real funding.
- Signal at the daily close of day i: close/close[i-1] - 1 >= TH (main 20 %) and the day's summed
  funding rate >= 0.05 % (longs pay clearly more than the 0.01 %/8 h base rate).
- Entry short at the open of day i+1. Stop fixed at entry + 1.5 x ATR14 (of day i). If the stop is hit
  intrabar, exit at max(open, stop). Otherwise exit at the close of the 5th day in the trade.
- One position per coin. Risk 0.6 % of the account to the stop, at most 2x notional.
- Costs 1/10/1 bps per side (as D2), plus cost x2 and x3 stress. Funding paid/received each day held.
Portfolio = sum of net trade returns in % of the account (not compounded).
Split 70/30 by calendar date over the whole data range (T1/T2).
"""
import json
from concurrent.futures import ThreadPoolExecutor

from d2_funding import COST, LEV, RISK, atr, load

MEMES = ["DOGE", "1000PEPE", "1000SHIB", "1000BONK", "1000FLOKI", "WIF", "BOME", "MEME", "POPCAT", "MEW",
         "NEIRO", "PNUT", "GOAT", "MOODENG", "TURBO", "1000SATS", "PEOPLE", "ACT", "PENGU", "TRUMP",
         "FARTCOIN", "SPX", "1000CAT", "MYRO", "DOGS", "HIPPO", "CHILLGUY", "BRETT", "1000RATS", "ORDI"]
STOP_ATR, HOLD, FUND_MIN = 1.5, 5, 0.0005


def trades_for(bars, th, fund_min, cost_mult, hold=HOLD):
    out, i = [], 15
    while i < len(bars) - 1:
        d, o, h, l, c, f = bars[i]
        prev = bars[i - 1][4]
        if prev > 0 and c / prev - 1 >= th and f >= fund_min:
            e = bars[i + 1][1]
            stop = e + STOP_ATR * atr(bars, i)
            dist = (stop - e) / e
            frac = min(RISK / dist, LEV)
            fund, exit_px, j = 0.0, None, i + 1
            while j < len(bars) and j <= i + hold:
                _, o2, h2, l2, c2, f2 = bars[j]
                fund += -frac * f2  # short: receives positive funding
                if h2 >= stop:
                    exit_px = max(o2, stop)
                    break
                if j == i + hold:
                    exit_px = c2
                    break
                j += 1
            if exit_px is None:  # data ended inside the trade
                break
            r = -(exit_px / e - 1) * frac
            out.append({"d": bars[i + 1][0], "x": bars[min(j, len(bars) - 1)][0],
                        "r": r - frac * COST * cost_mult - fund, "move": -(exit_px / e - 1)})
            i = j + 1
            continue
        i += 1
    return out


def stats(tr):
    gp = sum(t["r"] for t in tr if t["r"] > 0)
    gl = -sum(t["r"] for t in tr if t["r"] < 0)
    cum = peak = dd = 0.0
    for t in sorted(tr, key=lambda t: t["x"]):
        cum += t["r"]
        peak = max(peak, cum)
        dd = min(dd, cum - peak)
    return {"n": len(tr), "ret": round(100 * (gp - gl), 2), "pf": round(gp / gl, 2) if gl else None,
            "win": round(100 * sum(t["r"] > 0 for t in tr) / len(tr), 1) if tr else None,
            "worst": round(100 * min((t["r"] for t in tr), default=0), 2), "maxdd": round(100 * dd, 2)}


def run(data, th, fund_min, cost_mult=1.0):
    return [t for bars in data.values() for t in trades_for(bars, th, fund_min, cost_mult)]


def main():
    with ThreadPoolExecutor(8) as ex:
        loaded = dict(zip(MEMES, ex.map(lambda c: load(c + "USDT"), MEMES)))
    data = {c: b for c, b in loaded.items() if len(b) > 30}
    days = sorted({b[0] for bars in data.values() for b in bars})
    split = days[int(len(days) * 0.7)]
    variants = {"Haupt TH20 +Funding": (0.20, FUND_MIN), "TH15 +Funding": (0.15, FUND_MIN),
                "TH30 +Funding": (0.30, FUND_MIN), "TH20 ohne Funding-Filter": (0.20, -1.0)}
    out = {"coins": sorted(data), "split": split}
    lines = ["\n### P1 Meme-Pump-Fade (vorregistriert #2105)\n",
             f"Coins mit Daten: {len(data)} · Split T1/T2 am {split}\n",
             "| Variante | T1 % (PF, n) | T2 % (PF, n) | gesamt % | Trefferquote % | schlechtester Trade % | max. DD % | Kosten×2 % | Kosten×3 % |",
             "|---|---|---|---|---|---|---|---|---|"]
    for name, (th, fm) in variants.items():
        tr = run(data, th, fm)
        t1, t2 = stats([t for t in tr if t["d"] < split]), stats([t for t in tr if t["d"] >= split])
        a, x2, x3 = stats(tr), stats(run(data, th, fm, 2.0)), stats(run(data, th, fm, 3.0))
        out[name] = {"T1": t1, "T2": t2, "all": a, "cost2": x2, "cost3": x3}
        lines.append(f"| {name} | {t1['ret']} ({t1['pf']}, {t1['n']}) | {t2['ret']} ({t2['pf']}, {t2['n']}) | {a['ret']} | "
                     f"{a['win']} | {a['worst']} | {a['maxdd']} | {x2['ret']} | {x3['ret']} |")
    m = out["Haupt TH20 +Funding"]
    ok = (m["T1"]["ret"] > 0 and (m["T1"]["pf"] or 0) >= 1.2 and m["T2"]["ret"] > 0 and (m["T2"]["pf"] or 0) >= 1.2
          and m["cost2"]["ret"] >= 0 and m["all"]["n"] >= 60 and m["T2"]["n"] >= 20
          and out["TH15 +Funding"]["all"]["ret"] > 0 and out["TH30 +Funding"]["all"]["ret"] > 0)
    out["passed"] = ok
    lines.append(f"\n**Gate P1: {'BESTANDEN' if ok else 'NICHT bestanden'}**")
    print(json.dumps(out, indent=1))
    with open("summary.md", "a") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
