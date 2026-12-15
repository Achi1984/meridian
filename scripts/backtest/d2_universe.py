"""D2-U20: D2 on a broad fixed universe; gate only on 10 out-of-sample coins.

Pre-registered in issue #2105 (comment 7748863031). Paper research only.
"""
import json
import statistics
from concurrent.futures import ThreadPoolExecutor

from d2_funding import load, run

KNOWN = ["BTC", "ETH", "SOL", "XRP", "DOGE", "AVAX", "BNB", "ADA", "LINK", "DOT"]
NEW = ["LTC", "BCH", "TRX", "ATOM", "ETC", "XLM", "UNI", "FIL", "NEAR", "AAVE"]


def stats(tr, eq):
    gp = sum(t["r"] for t in tr if t["r"] > 0)
    gl = -sum(t["r"] for t in tr if t["r"] < 0)
    return {"n": len(tr), "ret": round((eq - 1) * 100, 2), "pf": round(gp / gl, 2) if gl else None}


def evaluate(coin):
    bars = load(coin + "USDT")
    if len(bars) < 200:
        return coin, {"error": f"only {len(bars)} bars"}
    cut = int(len(bars) * 0.7)
    t1 = stats(*reversed(run(bars[:cut])))
    t2 = stats(*reversed(run(bars[cut - 21:])))
    x2 = stats(*reversed(run(bars, cost_mult=2)))
    n_all = len(run(bars)[1])
    ok = (t1["ret"] > 0 and (t1["pf"] or 0) >= 1.1 and t2["ret"] > 0 and (t2["pf"] or 0) >= 1.2
          and x2["ret"] >= 0 and n_all >= 30)
    return coin, {"bars": len(bars), "T1": t1, "T2": t2, "x2": x2, "trades": n_all, "pass": ok}


def main():
    with ThreadPoolExecutor(4) as ex:
        res = dict(ex.map(evaluate, NEW + KNOWN))
    new_ok = [res[c] for c in NEW if "error" not in res[c]]
    passes = sum(v["pass"] for v in new_ok)
    ew_new = statistics.mean(v["T2"]["ret"] for v in new_ok) if new_ok else None
    all_ok = [v for v in res.values() if "error" not in v]
    ew_all = statistics.mean(v["T2"]["ret"] for v in all_ok) if all_ok else None
    passed = passes >= 6 and ew_new is not None and ew_new > 0
    res["_verdict"] = {"passesNew": passes, "ofNew": len(NEW), "ewT2New": ew_new, "ewT2All20": ew_all, "passed": passed}
    print(json.dumps(res, indent=1))
    lines = ["\n### D2-U20 (Out-of-Sample-Coins)\n",
             "| Coin | Gruppe | T1 Ret/PF | T2 Ret/PF | Kosten x2 | Trades | Gate |", "|---|---|---|---|---|---|---|"]
    for c in NEW + KNOWN:
        v = res[c]
        grp = "neu" if c in NEW else "bekannt"
        if "error" in v:
            lines.append(f"| {c} | {grp} | - | - | - | - | {v['error']} |")
            continue
        lines.append(f"| {c} | {grp} | {v['T1']['ret']}% / {v['T1']['pf']} | {v['T2']['ret']}% / {v['T2']['pf']} | "
                     f"{v['x2']['ret']}% | {v['trades']} | {'PASS' if v['pass'] else 'FAIL'} |")
    lines.append(f"\n**Verdikt:** {passes}/10 neue Coins, gleichgewichtete T2 neu {ew_new and round(ew_new, 2)}% "
                 f"(alle 20: {ew_all and round(ew_all, 2)}%) -> {'BESTANDEN' if passed else 'NICHT BESTANDEN'}")
    with open("summary.md", "a") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
