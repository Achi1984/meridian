"""D2-K: D2 with a cluster cap on altcoins (pre-registered in issue #2105, 17.12.2026).

Paper research only. Same rules, data, costs and funding as d2_funding.run, but all six coins are
simulated together day by day:
- Base: every coin trades independently (as the live D2 agent does today).
- Cap K: at most K open-or-pending positions in the same direction among the altcoins SOL, XRP, DOGE,
  AVAX. A further same-direction altcoin entry signal is skipped (the coin stays flat and may enter on a
  later signal). BTC and ETH are not capped. Same-day ties: coin order SOL, XRP, DOGE, AVAX.
Portfolio result = sum of the net trade returns in % of the account (not compounded), each trade sized
with the D2 risk of 0.6 % to the initial stop, at most 2x.
Split: 70/30 by calendar date (T1/T2). Max drawdown on the closed-trade curve by exit date.
"""
import json
import os

from d2_funding import COINS, COST, LEV, RISK, atr, load

ALTS = ("SOL", "XRP", "DOGE", "AVAX")
N, M = 20, 10


def simulate(data, cap=None, cost_mult=1.0):
    dates = sorted({b[0] for bars in data.values() for b in bars})
    idx = {c: {b[0]: i for i, b in enumerate(bars)} for c, bars in data.items()}
    st = {c: {"pos": None, "pending": None} for c in data}
    trades = []

    def alt_side_count(side):
        k = 0
        for c in ALTS:
            s = st.get(c)
            if not s:
                continue
            if s["pos"] and s["pos"]["side"] == side:
                k += 1
            elif s["pending"] and s["pending"][0] == "open" and s["pending"][1] == side:
                k += 1
        return k

    def close(c, px, d):
        p = st[c]["pos"]
        r = p["side"] * (px / p["entry"] - 1) * p["frac"]
        net = r - p["frac"] * COST * cost_mult - p["fund"]
        trades.append({"coin": c, "d": p["d"], "x": d, "r": net})
        st[c]["pos"] = None

    for d in dates:
        for c in data:  # executions at the open and stops
            i = idx[c].get(d)
            if i is None or i < max(N, M, 15) + 1:
                continue
            bars = data[c]
            _, o, h, l, cl, fund = bars[i]
            s = st[c]
            if s["pending"]:
                pend = s["pending"]
                s["pending"] = None
                if pend[0] == "open" and s["pos"] is None:
                    side, stop = pend[1], pend[2]
                    dist = abs(o - stop) / o
                    if dist > 0 and (side == 1 and stop < o or side == -1 and stop > o):
                        s["pos"] = {"side": side, "entry": o, "stop": stop, "frac": min(RISK / dist, LEV),
                                    "fund": 0.0, "d": d}
                elif pend[0] == "close" and s["pos"]:
                    close(c, o, d)
            p = s["pos"]
            if p:
                p["fund"] += p["side"] * p["frac"] * fund
                if (p["side"] == 1 and l <= p["stop"]) or (p["side"] == -1 and h >= p["stop"]):
                    close(c, min(o, p["stop"]) if p["side"] == 1 else max(o, p["stop"]), d)
                    s["skip_signal"] = True
        for c in data:  # signals at the close (base coin order = tie order)
            i = idx[c].get(d)
            s = st[c]
            if i is None or i < max(N, M, 15) + 1:
                s.pop("skip_signal", None)
                continue
            if s.pop("skip_signal", False):
                continue  # as in run(): no new signal on the bar the stop was hit
            bars = data[c]
            cl = bars[i][4]
            if s["pos"]:
                lo = min(b[4] for b in bars[i - M + 1:i + 1])
                hi = max(b[4] for b in bars[i - M + 1:i + 1])
                if (s["pos"]["side"] == 1 and cl <= lo) or (s["pos"]["side"] == -1 and cl >= hi):
                    s["pending"] = ("close",)
                continue
            up = cl >= max(b[4] for b in bars[i - N + 1:i + 1])
            dn = cl <= min(b[4] for b in bars[i - N + 1:i + 1])
            if up == dn:
                continue
            side = 1 if up else -1
            if cap is not None and c in ALTS and alt_side_count(side) >= cap:
                continue
            s["pending"] = ("open", side, cl - side * 2 * atr(bars, i))
    return trades, dates


def stats(trades, lo=None, hi=None):
    tr = [t for t in trades if (lo is None or t["d"] >= lo) and (hi is None or t["d"] < hi)]
    gp = sum(t["r"] for t in tr if t["r"] > 0)
    gl = -sum(t["r"] for t in tr if t["r"] < 0)
    cum = peak = dd = 0.0
    for t in sorted(tr, key=lambda t: t["x"]):
        cum += t["r"]
        peak = max(peak, cum)
        dd = min(dd, cum - peak)
    return {"n": len(tr), "ret": round(100 * (gp - gl), 2), "pf": round(gp / gl, 2) if gl else None,
            "maxdd": round(100 * dd, 2)}


def main():
    data = {c: load(c + "USDT") for c in COINS}
    out, lines = {}, ["\n### D2-K – Klumpenregel Altcoins (vorregistriert #2105)\n",
                      "| Variante | T1 % (PF) | T2 % (PF) | gesamt % | max. DD % | Kosten×2 % | Trades |",
                      "|---|---|---|---|---|---|---|"]
    caps = [None] + [int(k) for k in os.environ.get("CAPS", "2,1").split(",")]
    split = None
    for cap in caps:
        tr, dates = simulate(data, cap)
        split = split or dates[int(len(dates) * 0.7)]
        x2, _ = simulate(data, cap, cost_mult=2.0)
        row = {"T1": stats(tr, hi=split), "T2": stats(tr, lo=split), "all": stats(tr), "cost2": stats(x2)}
        name = "Basis" if cap is None else f"K={cap}"
        out[name] = row
        lines.append(f"| {name} | {row['T1']['ret']} ({row['T1']['pf']}) | {row['T2']['ret']} ({row['T2']['pf']}) | "
                     f"{row['all']['ret']} | {row['all']['maxdd']} | {row['cost2']['ret']} | {row['all']['n']} |")
    base = out["Basis"]
    for name, row in out.items():
        if name == "Basis":
            continue
        ok = (row["all"]["maxdd"] >= 0.8 * base["all"]["maxdd"]  # drawdown at least 20 % smaller (negative numbers)
              and row["T1"]["ret"] >= 0.8 * base["T1"]["ret"] and row["T2"]["ret"] >= 0.8 * base["T2"]["ret"]
              and row["cost2"]["ret"] >= 0)
        row["adopt"] = ok
        lines.append(f"| **{name}** | | | | | | **{'ÜBERNEHMEN' if ok else 'NICHT übernehmen'}** |")
    out["split"] = split
    print(json.dumps(out, indent=1))
    with open("summary.md", "a") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
