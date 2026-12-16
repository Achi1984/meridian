"""MT: slow multi-asset trend following, forward-only from 2026-12-17 (paper research only).

Pre-registered in issue #2105 (comment 7773276459). No orders. Deterministic, stateless:
each run recomputes the whole forward path from Yahoo daily closes.
"""
import datetime as dt
import json
import math
import sys

import pandas as pd
import yfinance as yf

MARKETS = {"BTC": "BTC-USD", "ETH": "ETH-USD", "SOL": "SOL-USD", "XAU": "GC=F", "XAG": "SI=F",
           "CL": "CL=F", "SPY": "SPY", "QQQ": "QQQ", "EWY": "EWY"}
FIRST_ALLOC = pd.Timestamp("2026-12-16")
LOOKBACKS = (90, 180, 365)
TARGET = 0.20 / len(MARKETS)
CAP, GROSS_MAX, COST = 0.5, 2.0, 12 / 1e4


def closes():
    start = (FIRST_ALLOC - pd.Timedelta(days=450)).strftime("%Y-%m-%d")
    cols = {}
    for name, tk in MARKETS.items():
        for attempt in range(4):
            df = yf.download(tk, start=start, interval="1d", auto_adjust=True, progress=False, threads=False)
            if len(df):
                break
        if not len(df):
            raise SystemExit(f"no data for {name} ({tk})")
        c = df["Close"]
        c = c.iloc[:, 0] if hasattr(c, "columns") else c
        c.index = pd.to_datetime(c.index).tz_localize(None).normalize()
        cols[name] = c[~c.index.duplicated(keep="last")]
    raw = pd.DataFrame(cols).sort_index()
    return raw, raw.ffill()  # ffilled calendar: non-trading assets carry their last close


def target_weights(raw, day):
    hist = raw.loc[:day]
    w = {}
    for m in MARKETS:
        s = hist[m].dropna()
        if len(s) < 300:
            w[m] = 0.0
            continue
        now = s.iloc[-1]
        sig = 0.0
        for lb in LOOKBACKS:
            past = s[s.index <= day - pd.Timedelta(days=lb)]
            sig += (1 if now > past.iloc[-1] else -1) / len(LOOKBACKS) if len(past) else 0
        rets = s.pct_change().dropna().iloc[-60:]
        vol = rets.std() * math.sqrt(365 if m in ("BTC", "ETH", "SOL") else 252)
        w[m] = max(-CAP, min(CAP, sig * TARGET / vol)) if vol > 0 else 0.0
    gross = sum(abs(v) for v in w.values())
    if gross > GROSS_MAX:
        w = {k: v * GROSS_MAX / gross for k, v in w.items()}
    return w


def main(out):
    raw, px = closes()
    days = px.index[px.index >= FIRST_ALLOC]
    eq, w, curve, costs, last_reb = 1.0, None, [], 0.0, None
    for i, d in enumerate(days):
        if w is not None:
            prev = days[i - 1]
            r = sum(w[m] * (px.at[d, m] / px.at[prev, m] - 1) for m in MARKETS if px.at[prev, m] > 0)
            eq *= 1 + r
        week = d.isocalendar()[:2]
        if w is None or week != last_reb:
            new = target_weights(raw, d)
            turnover = sum(abs(new[m] - (w or {}).get(m, 0.0)) for m in MARKETS)
            c = turnover * COST
            eq *= 1 - c
            costs += c
            w, last_reb = new, week
        curve.append((d.date().isoformat(), round(eq, 6)))
    rets = pd.Series([b for _, b in curve]).pct_change().dropna()
    sharpe = float(rets.mean() / rets.std() * math.sqrt(365)) if len(rets) > 20 and rets.std() > 0 else None
    res = {"asOf": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "id": "MERIDIAN-MT-FORWARD",
           "mode": "paper", "orders": 0, "firstAllocation": FIRST_ALLOC.date().isoformat(),
           "decisionDate": "2027-06-16", "returnPct": round(100 * (eq - 1), 2), "costsPct": round(100 * costs, 3),
           "sharpe": round(sharpe, 2) if sharpe is not None else None, "days": len(curve),
           "weights": {m: round(v, 4) for m, v in (w or {}).items()}, "curve": curve[-120:]}
    with open(out, "w") as f:
        json.dump(res, f, indent=1)
    lines = [f"### MT Multi-Asset-Trend (Forward ab {res['firstAllocation']})\n",
             f"Rendite {res['returnPct']} % · Kosten {res['costsPct']} % · Sharpe {res['sharpe']} · {res['days']} Tage\n",
             "| Markt | Gewicht |", "|---|---|"] + [f"| {m} | {v:+.1%} |" for m, v in res["weights"].items()]
    with open("summary.md", "a") as f:
        f.write("\n".join(lines) + "\n")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "meridian-forward-mt.json")
