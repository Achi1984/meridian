"""D2-MA: D2 rules on non-crypto markets (out-of-sample asset classes).

Pre-registered in issue #2105 (comment 7750720270). Paper research only.
Data: Yahoo Finance daily bars via yfinance (continuous futures have roll jumps).
"""
import json
import statistics

import yfinance as yf

from d2_funding import run

MARKETS = {"XAU": "GC=F", "XAG": "SI=F", "CL": "CL=F", "BZ": "BZ=F", "SPY": "SPY", "QQQ": "QQQ", "EWY": "EWY"}
START, END = "2012-01-01", "2026-12-01"


def bars_for(ticker):
    df = yf.download(ticker, start=START, end=END, interval="1d", auto_adjust=False, progress=False)
    if hasattr(df.columns, "levels"):
        df.columns = [c[0] for c in df.columns]
    df = df.dropna(subset=["Open", "High", "Low", "Close"])
    df = df[(df["Open"] > 0) & (df["Close"] > 0) & (df["Low"] > 0)]
    return [(int(ts.timestamp() * 1000), float(r.Open), float(r.High), float(r.Low), float(r.Close), 0.0)
            for ts, r in df.iterrows()]


def stats(tr, eq):
    gp = sum(t["r"] for t in tr if t["r"] > 0)
    gl = -sum(t["r"] for t in tr if t["r"] < 0)
    return {"n": len(tr), "ret": round((eq - 1) * 100, 2), "pf": round(gp / gl, 2) if gl else None}


def main():
    res = {}
    for name, tk in MARKETS.items():
        bars = bars_for(tk)
        if len(bars) < 500:
            res[name] = {"error": f"only {len(bars)} bars"}
            continue
        cut = int(len(bars) * 0.7)
        eq, tr = run(bars[:cut], with_funding=False)
        t1 = stats(tr, eq)
        eq, tr = run(bars[cut - 21:], with_funding=False)
        t2 = stats(tr, eq)
        eq, tr = run(bars, with_funding=False, cost_mult=2)
        x2 = stats(tr, eq)
        n_all = len(run(bars, with_funding=False)[1])
        ok = (t1["ret"] > 0 and (t1["pf"] or 0) >= 1.1 and t2["ret"] > 0 and (t2["pf"] or 0) >= 1.2
              and x2["ret"] >= 0 and n_all >= 30)
        import datetime as dt
        split = dt.datetime.utcfromtimestamp(bars[cut][0] / 1000).date().isoformat()
        res[name] = {"ticker": tk, "bars": len(bars), "split": split, "T1": t1, "T2": t2, "x2": x2,
                     "trades": n_all, "pass": ok}
    ok = [v for v in res.values() if "error" not in v]
    passes = sum(v["pass"] for v in ok)
    ew = statistics.mean(v["T2"]["ret"] for v in ok) if ok else None
    passed = passes >= 5 and ew is not None and ew > 0
    res["_verdict"] = {"passes": passes, "of": len(MARKETS), "ewT2": ew, "passed": passed}
    print(json.dumps(res, indent=1))
    lines = ["\n### D2-MA (andere Anlageklassen)\n",
             "| Markt | Ticker | Split | T1 Ret/PF | T2 Ret/PF | Kosten x2 | Trades | Gate |",
             "|---|---|---|---|---|---|---|---|"]
    for name in MARKETS:
        v = res[name]
        if "error" in v:
            lines.append(f"| {name} | {MARKETS[name]} | - | - | - | - | - | {v['error']} |")
            continue
        lines.append(f"| {name} | {v['ticker']} | {v['split']} | {v['T1']['ret']}% / {v['T1']['pf']} | "
                     f"{v['T2']['ret']}% / {v['T2']['pf']} | {v['x2']['ret']}% | {v['trades']} | "
                     f"{'PASS' if v['pass'] else 'FAIL'} |")
    lines.append(f"\n**Verdikt:** {passes}/7, gleichgewichtete T2 {ew and round(ew, 2)}% -> "
                 f"{'BESTANDEN' if passed else 'NICHT BESTANDEN'}")
    with open("summary.md", "a") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
