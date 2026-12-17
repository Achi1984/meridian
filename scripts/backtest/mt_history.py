"""MT-H: historical run of the unchanged MT rules (info only, pre-registered in #2105, 17.12.2026).

Uses mtrend_forward.target_weights as is. The MT decision stays with the forward test (16.06.2027).
"""
import json
import math

import pandas as pd
import yfinance as yf

import mtrend_forward as mt

TRACK_CUT = None
START, SIM_FROM, SIM_TO = "2014-01-01", pd.Timestamp("2015-06-01"), pd.Timestamp("2026-11-30")


def closes():
    cols = {}
    for name, tk in mt.MARKETS.items():
        for _ in range(4):
            df = yf.download(tk, start=START, end="2026-12-01", interval="1d", auto_adjust=True, progress=False,
                             threads=False)
            if len(df):
                break
        if not len(df):
            raise SystemExit(f"no data for {name} ({tk})")
        c = df["Close"]
        c = c.iloc[:, 0] if hasattr(c, "columns") else c
        c.index = pd.to_datetime(c.index).tz_localize(None).normalize()
        cols[name] = c[~c.index.duplicated(keep="last")]
    raw = pd.DataFrame(cols).sort_index()
    return raw, raw.ffill()


CONTRIB = {}


def simulate(raw, px, cost_mult=1.0, track=False):
    days = px.index[(px.index >= SIM_FROM) & (px.index <= SIM_TO)]
    eq, w, curve, last = 1.0, None, [], None
    for i, d in enumerate(days):
        if w is not None:
            prev = days[i - 1]
            parts = {m: w[m] * (px.at[d, m] / px.at[prev, m] - 1) for m in mt.MARKETS
                     if pd.notna(px.at[prev, m]) and pd.notna(px.at[d, m]) and px.at[prev, m] > 0}
            if track:  # diagnostic: contribution per market and period (simple sum, in % of equity)
                key = "T2" if d >= TRACK_CUT else "T1"
                for m, v in parts.items():
                    CONTRIB.setdefault(key, {}).setdefault(m, 0.0)
                    CONTRIB[key][m] += v * 100
                big = {m: round(v * 100, 2) for m, v in parts.items() if abs(v) > 0.03}
                if big:
                    CONTRIB.setdefault("days_over_3pct", []).append([d.date().isoformat(), big])
            eq *= 1 + sum(parts.values())
        week = d.isocalendar()[:2]
        if w is None or week != last:
            new = mt.target_weights(raw, d)
            eq *= 1 - sum(abs(new[m] - (w or {}).get(m, 0.0)) for m in mt.MARKETS) * mt.COST * cost_mult
            w, last = new, week
        curve.append((d, eq))
    return pd.Series([e for _, e in curve], index=[d for d, _ in curve])


def stats(s):
    r = s.pct_change().dropna()
    dd = (s / s.cummax() - 1).min()
    years = (s.index[-1] - s.index[0]).days / 365.25
    return {"from": s.index[0].date().isoformat(), "to": s.index[-1].date().isoformat(),
            "ret_pct": round(100 * (s.iloc[-1] / s.iloc[0] - 1), 2),
            "cagr_pct": round(100 * ((s.iloc[-1] / s.iloc[0]) ** (1 / years) - 1), 2),
            "sharpe": round(float(r.mean() / r.std() * math.sqrt(365)), 2), "maxdd_pct": round(100 * dd, 2)}


def main():
    global TRACK_CUT
    raw, px = closes()
    s = simulate(raw, px)
    cut = s.index[int(len(s) * 0.7)]
    TRACK_CUT = cut
    simulate(raw, px, track=True)
    t1, t2 = stats(s[s.index <= cut]), stats(s[s.index >= cut])
    x2 = stats(simulate(raw, px, cost_mult=2.0))
    ok = lambda t: t["ret_pct"] > 0 and t["sharpe"] >= 0.5
    res = {"T1": t1, "T2": t2, "all": stats(s), "cost2_all": x2, "criterion_T1": ok(t1), "criterion_T2": ok(t2),
           "contrib_pct": {k: {m: round(v, 2) for m, v in d.items()} for k, d in CONTRIB.items() if k != "days_over_3pct"},
           "days_over_3pct": CONTRIB.get("days_over_3pct", []),
           "note": "info only; MT decision stays with forward test on 2027-06-16"}
    print(json.dumps(res, indent=1))
    with open("summary.md", "a") as f:
        f.write("\n### MT-H historisch (nur Info)\n\n```\n" + json.dumps(res, indent=1) + "\n```\n")


if __name__ == "__main__":
    main()
