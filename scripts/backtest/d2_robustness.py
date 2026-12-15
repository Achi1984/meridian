"""D2 robustness check with vectorbt (paper research only, no rule changes).

1. Lookahead check (freqtrade-style): signals computed on truncated data must equal
   signals computed on the full history for every bar before the cut.
2. Parameter plateau: Donchian entry N x exit M grid, T2 (last 30 %) return per coin.
   Tells whether 20/10 sits on a broad plateau or on an isolated peak. No tuning.
3. Walk-forward by calendar year for the live 20/10 rules.
Sizing here is 100 % equity per position without leverage, so returns are relative only.
"""
import json
import random
import sys

import numpy as np
import pandas as pd
import vectorbt as vbt

FEE = (1 + 10 + 1) / 1e4  # per side
COINS = ["BTC", "ETH", "SOL", "XRP", "DOGE", "AVAX"]
NS = [10, 15, 20, 30, 40, 55]
MS = [5, 10, 15, 20]


def to_df(bars):
    df = pd.DataFrame(bars, columns=["t", "open", "high", "low", "close", "fund"])
    df.index = pd.to_datetime(df["t"], unit="ms", utc=True)
    return df.drop(columns=["t"])


def signals(df, n, m):
    c = df["close"]
    up = c >= c.rolling(n).max()
    dn = c <= c.rolling(n).min()
    long_entry = up & ~dn
    short_entry = dn & ~up
    long_exit = c <= c.rolling(m).min()
    short_exit = c >= c.rolling(m).max()
    tr = pd.concat([df["high"] - df["low"], (df["high"] - c.shift()).abs(), (df["low"] - c.shift()).abs()], axis=1).max(axis=1)
    stop = 2 * tr.rolling(14).mean() / c
    return long_entry, long_exit, short_entry, short_exit, stop


def portfolio(df, n, m):
    le, lx, se, sx, stop = signals(df, n, m)
    # signal at close of bar t, executed at open of bar t+1
    sh = lambda s: s.shift(1).fillna(False).astype(bool)
    return vbt.Portfolio.from_signals(
        df["close"], entries=sh(le), exits=sh(lx), short_entries=sh(se), short_exits=sh(sx),
        price=df["open"], open=df["open"], high=df["high"], low=df["low"],
        sl_stop=stop.shift(1), fees=FEE, freq="1D", init_cash=1.0,
    )


def lookahead_check(df, n=20, m=10, cuts=25):
    full = signals(df, n, m)
    bad = 0
    rnd = random.Random(42)
    for _ in range(cuts):
        k = rnd.randint(100, len(df) - 1)
        part = signals(df.iloc[:k], n, m)
        for a, b in zip(full, part):
            fa, fb = a.iloc[:k].fillna(-1), b.fillna(-1)
            bad += int((fa != fb).sum())
    return bad


def main(load):
    out = {"lookahead_mismatches": 0, "grid_T2": {}, "years": {}}
    grid = {(n, m): [] for n in NS for m in MS if m < n}
    for coin in COINS:
        df = to_df(load(coin + "USDT"))
        out["lookahead_mismatches"] += lookahead_check(df)
        cut = int(len(df) * 0.7)
        t2 = df.iloc[cut - 60:]
        for (n, m) in grid:
            pf = portfolio(t2, n, m)
            grid[(n, m)].append(float(pf.total_return()))
        pf = portfolio(df, 20, 10)
        eq = pf.value()
        yearly = eq.groupby(eq.index.year).apply(lambda s: s.iloc[-1] / s.iloc[0] - 1)
        out["years"][coin] = {int(y): round(100 * float(v), 1) for y, v in yearly.items()}
    for (n, m), rets in grid.items():
        out["grid_T2"][f"{n}/{m}"] = {"median": round(100 * float(np.median(rets)), 1),
                                      "positive": sum(r > 0 for r in rets)}
    print(json.dumps(out, indent=1))
    lines = ["\n### D2 Robustheit (vectorbt)\n",
             f"**Lookahead-Prüfung:** {out['lookahead_mismatches']} Abweichungen (0 = sauber)\n",
             "**T2-Median je Einstieg N / Ausstieg M** (positive Coins von 6 in Klammern)\n",
             "| N \\ M | " + " | ".join(str(m) for m in MS) + " |", "|---" * (len(MS) + 1) + "|"]
    for n in NS:
        cells = []
        for m in MS:
            g = out["grid_T2"].get(f"{n}/{m}")
            cells.append(f"{g['median']}% ({g['positive']})" if g else "-")
        lines.append(f"| {n} | " + " | ".join(cells) + " |")
    years = sorted({y for v in out["years"].values() for y in v})
    lines += ["\n**20/10 je Kalenderjahr**\n", "| Coin | " + " | ".join(map(str, years)) + " |", "|---" * (len(years) + 1) + "|"]
    for c, v in out["years"].items():
        lines.append(f"| {c} | " + " | ".join(f"{v.get(y, '-')}%" for y in years) + " |")
    with open("summary.md", "a") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    from d2_funding import load
    main(load)
