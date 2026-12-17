"""D2-TP / D3-TP: Donchian with staged take-profits (pre-registered in issue #2105, 17.12.2026).

Paper research only. Base rules are identical to d2_funding.run (real funding included).
Changes:
- R = |entry - initial stop|. Sell 25 % of the initial size at +1R, +2R and +4R
  (intraday via high/low; filled at the level, or at the open if the open is already beyond it).
- After the 1R partial the stop moves to the entry price.
- The rest exits via the normal channel exit or the stop.
- Within one bar the stop is checked first, then the partials. After each partial the (possibly moved)
  stop is checked again against the same bar; if the bar's range reaches it, the rest closes at the stop
  (conservative, intrabar order unknown; review finding on PR #2126, 17.12.2026).
- Each partial pays its share of the exit costs.
"""
import json
import os
import statistics

from d2_funding import COINS as D2_COINS, COST, LEV, RISK, atr, load

COINS = [c for c in os.environ.get("COINS", ",".join(D2_COINS)).split(",") if c.strip()] or list(D2_COINS)
LEVELS = (1.0, 2.0, 4.0)
PART = 0.25


def run(bars, staged=True, cost_mult=1.0, n=20, m=10):
    eq, pos, trades, pending = 1.0, None, [], None

    def realize(px, share):
        nonlocal eq
        r = pos["side"] * (px / pos["entry"] - 1) * pos["frac"] * share
        eq += pos["eq0"] * r - pos["eq0"] * pos["frac"] * share * COST * cost_mult / 2
        pos["r"] += r
        pos["left"] -= share

    def finish():
        trades.append({"d": pos["d"], "r": pos["r"]})

    for i in range(max(n, m, 15) + 1, len(bars)):
        d, o, h, l, c, fund = bars[i]
        if pending:
            if pending[0] == "open" and pos is None:
                side, stop = pending[1], pending[2]
                dist = abs(o - stop) / o
                if dist > 0 and (side == 1 and stop < o or side == -1 and stop > o):
                    frac = min(RISK / dist, LEV)
                    pos = {"side": side, "entry": o, "stop": stop, "R": abs(o - stop), "frac": frac,
                           "eq0": eq, "d": d, "r": 0.0, "left": 1.0, "hits": 0}
                    eq -= eq * frac * COST * cost_mult / 2
            elif pending[0] == "close" and pos:
                realize(o, pos["left"])
                finish()
                pos = None
            pending = None
        if pos:
            eq -= pos["side"] * pos["frac"] * pos["eq0"] * pos["left"] * fund
            s = pos["side"]
            if (s == 1 and l <= pos["stop"]) or (s == -1 and h >= pos["stop"]):
                px = min(o, pos["stop"]) if s == 1 else max(o, pos["stop"])
                realize(px, pos["left"])
                finish()
                pos = None
                continue
            while staged and pos["hits"] < len(LEVELS):
                lvl = pos["entry"] + s * LEVELS[pos["hits"]] * pos["R"]
                if (s == 1 and h >= lvl) or (s == -1 and l <= lvl):
                    px = max(o, lvl) if s == 1 else min(o, lvl)
                    realize(px, PART)
                    pos["hits"] += 1
                    if pos["hits"] == 1:
                        pos["stop"] = pos["entry"]
                    # Conservative: the bar's range may also have touched the (new) stop after this
                    # partial; with unknown intrabar order, assume it did and close the rest there.
                    if (s == 1 and l <= pos["stop"]) or (s == -1 and h >= pos["stop"]):
                        realize(pos["stop"], pos["left"])
                        finish()
                        pos = None
                        break
                else:
                    break
            if pos is None:
                continue
        closesn = [b[4] for b in bars[i - n + 1:i + 1]]
        closesm = [b[4] for b in bars[i - m + 1:i + 1]]
        if pos:
            if (pos["side"] == 1 and c <= min(closesm)) or (pos["side"] == -1 and c >= max(closesm)):
                pending = ("close",)
            continue
        up, dn = c >= max(closesn), c <= min(closesn)
        if up != dn:
            side = 1 if up else -1
            pending = ("open", side, c - side * 2 * atr(bars, i))
    return eq, trades


def seg(bars, a, b, **kw):
    eq, tr = run(bars[a:b], **kw)
    gp = sum(t["r"] for t in tr if t["r"] > 0)
    gl = -sum(t["r"] for t in tr if t["r"] < 0)
    return {"n": len(tr), "ret": round((eq - 1) * 100, 2), "pf": round(gp / gl, 2) if gl else None}


def gate(t1, t2, x2, n):
    return (t1["ret"] > 0 and (t1["pf"] or 0) >= 1.1 and t2["ret"] > 0 and (t2["pf"] or 0) >= 1.2
            and x2["ret"] >= 0 and n >= 30)


def main():
    out = {}
    lines = ["\n### D2-TP / D3-TP – gestaffelte Gewinnmitnahme (vorregistriert #2105)\n",
             "| Variante | Coin | T1 % (PF) | T2 % (PF) | Basis T2 % | Kosten×2 % | Trades | Gate |",
             "|---|---|---|---|---|---|---|---|"]
    data = {c: load(c + "USDT") for c in COINS}
    for name, n, m in (("D2", 20, 10), ("D3", 40, 15)):
        passed, t2v, t2b = 0, [], []
        for c, bars in data.items():
            cut = int(len(bars) * 0.7)
            w = max(n, m, 15) + 1
            t1 = seg(bars, 0, cut, n=n, m=m)
            t2 = seg(bars, cut - w, len(bars), n=n, m=m)
            base = seg(bars, cut - w, len(bars), staged=False, n=n, m=m)
            x2 = seg(bars, 0, len(bars), cost_mult=2.0, n=n, m=m)
            al = seg(bars, 0, len(bars), n=n, m=m)
            ok = gate(t1, t2, x2, al["n"])
            passed += ok
            t2v.append(t2["ret"])
            t2b.append(base["ret"])
            out.setdefault(name, {})[c] = {"T1": t1, "T2": t2, "baseT2": base, "cost2": x2, "all": al, "gate": ok}
            lines.append(f"| {name}-TP | {c} | {t1['ret']} ({t1['pf']}) | {t2['ret']} ({t2['pf']}) | {base['ret']} | "
                         f"{x2['ret']} | {al['n']} | {'✅' if ok else '❌'} |")
        med, medb = statistics.median(t2v), statistics.median(t2b)
        adopt = passed >= max(2, (2 * len(COINS) + 2) // 3) and med > medb
        out[name]["summary"] = {"passed": passed, "t2_median": med, "base_t2_median": medb, "adopt": adopt}
        lines.append(f"| **{name}-TP** | **{passed}/{len(COINS)} bestanden** | | T2-Median {med:.2f} | Basis {medb:.2f} | | | "
                     f"**{'ÜBERNEHMEN' if adopt else 'NICHT übernehmen'}** |")
    print(json.dumps(out, indent=1))
    with open("summary.md", "a") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
