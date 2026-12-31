"""ME1 audit. Uses the bot's own build/target/book unchanged. Read-only research, no orders.
Usage: python3 audit.py DATA_DIR OUT.json   (files: see RESULTS.md)"""
import datetime as dt
import json
import os
import sys

import numpy as np
import pandas as pd
import statsmodels.api as sm

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../scripts/backtest"))
import month_end_flow as M  # noqa: E402

D, OUT = sys.argv[1], sys.argv[2]
NOW = dt.datetime(2026, 12, 30, 23, 0, tzinfo=dt.timezone.utc)
COSTS = {  # bp per side (SPY, IEF, TLT), borrow p.a. (SPY, IEF), spread financing, TLT capital
    "K0": dict(c=(1, 1, 2), b=(0, 0), fin=(0, 0.0), tlt=(0, .04)),
    "K1": dict(c=(1, 2, 2), b=(.003, .0075), fin=(0, .01), tlt=(1, 0.0)),
    "K2": dict(c=(2, 4, 4), b=(.006, .015), fin=(1, .015), tlt=(1, .015)),
}
REG = {"T+3": ("2003-01", "2017-08"), "T+2": ("2017-09", "2024-04"), "T+1": ("2024-06", "2026-11"),
       "E": ("2003-01", "2026-11"), "Dez 2026": ("2026-12", "2026-12")}
R = {}


def fred(name):
    s = pd.read_csv(f"{D}/{name}.csv", index_col=0, parse_dates=True).iloc[:, 0]
    return pd.to_numeric(s, errors="coerce").dropna() / 100


def french(path, monthly=False, table=0):
    """First (value-weighted) table of a French CSV."""
    rows, head, n = [], None, 0
    for line in open(path, encoding="latin1"):
        p = [x.strip() for x in line.rstrip().split(",")]
        if len(p) > 2 and p[0] == "" and head is None:
            head = p[1:]
        elif head and p[0].isdigit() and len(p[0]) == (6 if monthly else 8):
            rows.append([p[0]] + [float(x) for x in p[1:len(head) + 1]])
        elif rows:
            break
    d = pd.DataFrame(rows, columns=["d"] + head).set_index("d")
    d.index = pd.PeriodIndex(d.index, freq="M") if monthly else pd.to_datetime(d.index)
    return d.where(d > -99) / 100


tb = fred("DTB3") if os.path.exists(f"{D}/DTB3.csv") else fred("tb3")
ff = french(f"{D}/../ff/F-F_Research_Data_Factors_daily.csv")
ffm = french(f"{D}/../ff/F-F_Research_Data_Factors.csv", True)


def run(px):
    rows = M.build(px)
    days = [r["day"] for r in rows]
    per = {}
    for x in days:
        per.setdefault((x.year, x.month), []).append(x)
    T, W = {}, []
    for i in range(5, len(rows) - 1):
        n = days[i + 1]
        m = per[(n.year, n.month)]
        left = M.sessions_left(n) if n.year >= 2026 else len(m) - 1 - m.index(n)
        t = M.target(rows, i, n, left)
        T[n.isoformat()] = t
        if left == 0:
            T["exit:" + n.isoformat()] = True
        th = max(-1.0, min(1.0, -rows[i]["th"] / M.SCALE))
        W.append(dict(day=n, reb=t["reb"], tlt=t["tlt"], thr=th / 2, cal=t["reb"] - th / 2, left=left, ca=rows[i]["ca"]))
    k0 = pd.DataFrame(M.book(rows, T, days[5].isoformat()))
    k0.index = pd.to_datetime(k0.pop("day"))
    w = pd.DataFrame(W)
    w.index = pd.to_datetime(w.pop("day"))
    r = pd.DataFrame(rows)
    r.index = pd.to_datetime(r.pop("day"))
    return k0, w.reindex(k0.index), r.reindex(k0.index)


def costed(w, r, key, leg="reb"):
    """Daily net results from weights, separate from book(); K0 must equal the bot."""
    k = COSTS[key]
    c = [x / 1e4 for x in k["c"]]
    gap = pd.Series(w.index, w.index).diff().dt.days.fillna(1)
    y = tb.reindex(w.index.union(tb.index)).ffill().shift(1).reindex(w.index)
    cur, prev = w[leg], w[leg].shift(1).fillna(0)
    turn = (cur - prev).abs() * (c[0] + c[1])
    sp = r.SPY - r.IEF
    A = cur * sp - turn
    B = prev * (r.SPY_on - r.IEF_on) + cur * (r.SPY_id - r.IEF_id) - turn
    f = (k["fin"][0] * y + k["fin"][1]) * gap / 365
    for name, pos in (("A", cur), ("B", prev)):  # weight held overnight into this session
        bor = np.where(pos < 0, k["b"][0], k["b"][1]) * gap / 365
        cost = pos.abs() * (f + bor)
        if name == "A":
            A = A - cost
        else:
            B = B - cost
    cap = (.04 / 252 if key == "K0" else (y * k["tlt"][0] + k["tlt"][1]) * gap / 365)
    ent = (w.tlt == 1) & (w.tlt.shift(1).fillna(0) == 0)
    ex = (w.tlt == 1) & (w.left == 0)
    tl = w.tlt * (r.TLT - cap) - (ent.astype(int) + ex.astype(int)) * c[2]
    return pd.DataFrame({"rebA": A, "rebB": B, "tlt": tl, "A": A + tl, "B": B + tl})


def nw(x, lags=3):
    x = np.asarray(x, float)
    if len(x) < 5:
        return float("nan")
    return float(sm.OLS(x, np.ones(len(x))).fit(cov_type="HAC", cov_kwds={"maxlags": lags}).tvalues[0])


def pf(x):
    n = -x[x < 0].sum()
    return round(float(x[x > 0].sum() / n), 2) if n > 0 else None


def metr(d):
    d = d.dropna()
    m = d.groupby(d.index.to_period("M")).sum()
    eq = (1 + d).cumprod()
    dd = (eq / np.maximum(eq.cummax(), 1) - 1).min()
    k = max(1, round(.05 * len(m)))
    return dict(months=len(m), days=len(d), active_days=int((d != 0).sum()), net_pa=round(1200 * m.mean(), 2), t=round(nw(m), 2),
                sharpe=round(float(m.mean() / m.std() * 12 ** .5), 2) if len(m) > 2 else None, pf_month=pf(m), pf_day=pf(d),
                maxdd=round(100 * dd, 1), hit=round(100 * float((m > 0).mean())), ex_top5=round(1200 * m.sort_values()[:-k].mean(), 2))


def cut(s, a, b):
    p = s.index.to_period("M")
    return s[(p >= a) & (p <= b)]


# ---- 1 ME1 per regime ----
px = {s: M.parse(json.load(open(f"{D}/y_{s}.json")), NOW, s) for s in M.SYMBOLS}
M.check_history(px)
k0, w, r = run(px)
bk = {k: costed(w, r, k) for k in COSTS}
R["selfcheck_K0_max_abs_diff"] = float((bk["K0"][["rebA", "rebB", "tlt"]] - k0[["rebA", "rebB", "tlt"]]).loc["2003":].abs().max().max())
R["last_session"] = str(k0.index[-1].date())
R["me1"] = {k: {g: {c: metr(cut(b[c], *ab)) for c in b} for g, ab in REG.items()} for k, b in bk.items()}
R["years_K1_B"] = {str(y): round(100 * v, 1) for y, v in cut(bk["K1"].B, "2003-01", "2026-11").groupby(lambda x: x.year).sum().items()}
R["turnover_pa"] = round(float(2 * w.reb.diff().abs()["2003":"2026-11"].sum() / (287 / 12)), 1)
R["mean_abs_reb"] = round(float(w.reb.abs()["2003":].mean()), 3)

# ---- 2 reform test ----
rng = np.random.default_rng(20261231)


def welch(post, pre):
    d = post.mean() - pre.mean()
    se = (post.var() / len(post) + pre.var() / len(pre)) ** .5
    return d, se


def boot(x, y, n=5000, b=3):
    def draw(z):
        s = rng.integers(0, len(z), (n, len(z) // b + 1))
        return z[(s[:, :, None] + np.arange(b)) % len(z)].reshape(n, -1)[:, :len(z)].mean(1)
    q = draw(x.values) - draw(y.values)
    return [round(1200 * v, 1) for v in np.percentile(q, [2.5, 97.5])]


R["reform"] = {}
for key in ("K0", "K1"):
    for c in ("A", "B", "rebB", "tlt"):
        m = bk[key][c].groupby(bk[key].index.to_period("M")).sum()["2003-01":"2026-11"]
        for name, post, pre in (("T+1 vs T+2", "T+1", "T+2"), ("T+2 vs T+3", "T+2", "T+3")):
            x, y = m[REG[post][0]:REG[post][1]], m[REG[pre][0]:REG[pre][1]]
            d, se = welch(x, y)
            z = m.drop(pd.Period("2024-05"), errors="ignore").values
            pl = [z[i:i + len(x)].mean() - z[i - len(y):i].mean() for i in range(len(y), len(z) - len(x) + 1)] if len(y) + len(x) < len(z) else []
            R["reform"][f"{key} {c} {name}"] = dict(diff_pa=round(1200 * d, 2), t=round(d / se, 2), ci=boot(x, y), mde80_pa=round(1200 * 2.8 * se, 1),
                                                    placebo_n=len(pl), placebo_share_le=round(float(np.mean(np.array(pl) <= d)), 2) if pl else None)

# ---- 3 clock shift ----
def tau(idx):
    s = pd.Series(1, idx)
    return -(s.groupby(idx.to_period("M")).cumcount(ascending=False))


def contrast(s, a, b, post, pre):
    """bp: change of (tau a - tau b) after the reform, one observation per month."""
    t = tau(s.index)
    p = s.index.to_period("M")
    x = (s[t == a].groupby(p[t == a]).sum() - s[t == b].groupby(p[t == b]).sum()).dropna() * 1e4
    po, pr = x[post[0]:post[1]], x[pre[0]:pre[1]]
    d, se = welch(po, pr)
    pooled = (((len(po) - 1) * po.var() + (len(pr) - 1) * pr.var()) / (len(po) + len(pr) - 2) * (1 / len(po) + 1 / len(pr))) ** .5
    return dict(bp=round(d, 1), se_robust=round(se, 1), se_ols=round(pooled, 1), t=round(d / se, 2), n_post=len(po), n_pre=len(pr), post_level=round(po.mean(), 1), pre_level=round(pr.mean(), 1))


st = pd.read_stata(f"{D}/momentum_daily.dta").set_index("date").sort_index()
fr = french(f"{D}/../ff/10_Portfolios_Prior_12_2_Daily.csv")
dec = pd.DataFrame({"L": fr["Lo PRIOR"], "W": fr["Hi PRIOR"]}).join(ff, how="inner")
dec["Lx"] = dec.L - dec["Mkt-RF"] - dec.RF
stl = st.losers_vw - st.mktrf
etf = r.loc["2003":"2026-11"]
R["clock"] = {
    "Studie D1-Markt T+1, ab 1980": contrast(stl["1980":], -4, -3, ("2024-06", "2025-12"), ("1980-01", "2024-04")),
    "Studie D1-Markt T+1, ab 09.2017": contrast(stl["1980":], -4, -3, ("2024-06", "2025-12"), ("2017-09", "2024-04")),
    "Studie D1-Markt T+2 (2017)": contrast(stl["1980":], -5, -4, ("2017-09", "2024-04"), ("1995-07", "2017-08")),
    "French D1-Markt T+1, gleicher Zeitraum": contrast(dec.Lx["1980":], -4, -3, ("2024-06", "2025-12"), ("1980-01", "2024-04")),
    "French D1-Markt nur 01-10.2026 (nach Studie)": contrast(dec.Lx["1980":], -4, -3, ("2026-01", "2026-10"), ("1980-01", "2024-04")),
    "French D1-Markt T+1 bis 10.2026": contrast(dec.Lx["1980":], -4, -3, ("2024-06", "2026-10"), ("1980-01", "2024-04")),
}
for n, s in (("SPY", etf.SPY), ("TLT", etf.TLT), ("SPY-IEF", etf.SPY - etf.IEF)):
    R["clock"][n + " T+1"] = contrast(s, -4, -3, REG["T+1"], REG["T+2"])
    R["clock"][n + " T+2"] = contrast(s, -5, -4, REG["T+2"], REG["T+3"])
R["profile_bp"] = {}
for n, s in (("TLT", etf.TLT), ("SPY", etf.SPY), ("Rebalancing A K0", k0.rebA["2003":"2026-11"])):
    for g in ("T+3", "T+2", "T+1"):
        x = cut(s, *REG[g])
        t = tau(x.index)
        R["profile_bp"][f"{n} {g}"] = {str(k): round(1e4 * x[t == k].mean(), 1) for k in range(-9, 1)}
R["study_headline"] = {}
for nm, s, a, b in (("Autorendatei 1980-2025", st, "1980", "2025"), ("French 2026-01..10", None, "2026", "2026"), ("French 1980-2025", None, "1980", "2025"),
                    ("French T+1 06.2024-10.2026", None, "2024-06", "2026-10")):
    q = s.wml_vw if s is not None else dec.W - dec.L
    q = q[a:b]
    t = tau(q.index) if s is None else s.t[a:b]
    i, o = q[(t >= -9) & (t <= -4)], q[(t < -9) | (t > -4)]
    R["study_headline"][nm] = dict(pretom_bp=round(1e4 * i.mean(), 2), t=round(nw(i, 5), 2), rest_bp=round(1e4 * o.mean(), 2), t_rest=round(nw(o, 5), 2), n=len(q),
                                   wealth_pretom=round(float((1 + i).prod()), 2), wealth_rest=round(float((1 + o).prod()), 2))
j = pd.concat([st.wml_vw, dec.W - dec.L], axis=1).dropna()["1980":]
R["study_vs_french_corr"] = round(float(j.corr().iloc[0, 1]), 3)

# ---- 4 mechanisms ----
R["components"] = {}
for leg, nm in (("thr", "Schwelle"), ("cal", "Kalender")):
    b = costed(w, r, "K1", leg)
    R["components"][nm] = {g: {c: metr(cut(b["reb" + c], *REG[g])) for c in "AB"} for g in ("E", "T+3", "T+2", "T+1")}
# falsification: same calendar signal on every other five-day window
sp = (r.SPY - r.IEF)["2003":"2026-11"]
ca = r.ca["2003":"2026-11"]
t = tau(sp.index)
R["calendar_window_bp"] = {}
sig = -np.sign(ca.shift(1))
for k in range(0, 14):
    sel = (t <= -k) & (t > -k - 5)
    x = (sig * sp)[sel]
    x = x.groupby(x.index.to_period("M")).sum() * 1e4
    R["calendar_window_bp"][str(-k)] = dict(bp=round(x.mean(), 1), t=round(nw(x), 2))
def win(s, a, b):
    t = tau(s.index)
    x = s[(t >= a) & (t <= b)]
    return x.groupby(x.index.to_period("M")).sum()
R["pressure_bp"] = {}
for n, s in (("Markt (SPY)", etf.SPY), ("TLT", etf.TLT), ("Verlierer minus Markt (French)", dec.Lx["2003":"2026-10"])):
    for g in ("T+3", "T+2", "T+1", "E"):
        for lab, a, b in (("PreTOM", -9, -4), ("Ende", -3, 0)):
            x = win(cut(s, *REG[g]), a, b) * 1e4
            R["pressure_bp"][f"{n} {g} {lab}"] = dict(bp=round(x.mean(), 1), t=round(nw(x), 2), n=len(x))
# residual momentum on 49 industries
im = french(f"{D}/../ff/49_Industry_Portfolios.csv", True)
idd = french(f"{D}/../ff/49_Industry_Portfolios_Daily.csv")["1979":]
F = ffm[["Mkt-RF", "SMB", "HML"]]
ex = im.sub(ffm.RF, axis=0)
res, raw = {}, {}
dp = idd.index.to_period("M")
for p in pd.period_range("1980-01", "2026-10", freq="M"):
    h = pd.period_range(p - 36, p - 1, freq="M")
    y = ex.loc[h].dropna(axis=1)
    X = np.c_[np.ones(36), F.loc[h].values]
    e = y.values - X @ np.linalg.lstsq(X, y.values, rcond=None)[0]
    e = pd.DataFrame(e, h, y.columns).iloc[-12:-1]
    d = idd[dp == p]
    for store, sc in ((res, e.sum() / e.std()), (raw, y.iloc[-12:-1].sum())):
        o = sc.sort_values().index
        store[p] = d[o[-5:]].mean(axis=1) - d[o[:5]].mean(axis=1)
mom = pd.DataFrame({"residual": pd.concat(res.values()), "raw": pd.concat(raw.values())})
R["residual_momentum"] = {}
for c in mom:
    for a, b in (("1980-01", "2026-10"), ("2003-01", "2026-10"), ("2017-09", "2024-04"), ("2024-06", "2026-10")):
        x = cut(mom[c], a, b)
        i, o = win(x, -9, -4) * 1e4, (x.groupby(x.index.to_period("M")).sum() - win(x, -9, -4)) * 1e4
        R["residual_momentum"][f"{c} {a}..{b}"] = dict(month_bp=round(i.mean() + o.mean(), 1), t=round(nw(i + o), 2), pretom_bp=round(i.mean(), 1), t_pretom=round(nw(i), 2),
                                                       rest_bp=round(o.mean(), 1), t_rest=round(nw(o), 2), n=len(i))
ms = lambda s: s.groupby(s.index.to_period("M")).sum()  # noqa: E731
Z = pd.DataFrame({"Markt": ms(ff["Mkt-RF"]), "Anleihe": ms(r.IEF), "Verlierer-Druck": -win(dec.Lx, -9, -4), "Residual": ms(mom.residual), "Roh": ms(mom.raw)})
Y = pd.DataFrame({"Rebalancing A": ms(bk["K1"].rebA), "Rebalancing B": ms(bk["K1"].rebB), "TLT": ms(bk["K1"].tlt)})
J = Y.join(Z, how="inner").dropna()["2003-01":"2026-10"]
R["corr"] = J.corr().round(2).loc[list(Y) , list(Y) + list(Z)].to_dict("index")
R["regress"] = {}
for c in Y:
    f = sm.OLS(J[c], sm.add_constant(J[list(Z)])).fit(cov_type="HAC", cov_kwds={"maxlags": 3})
    R["regress"][c] = dict(alpha_pa=round(1200 * f.params["const"], 2), t_alpha=round(f.tvalues["const"], 2), r2=round(f.rsquared, 3), t={k: round(v, 2) for k, v in f.tvalues.items() if k != "const"}, n=int(f.nobs))

# ---- V: 1980-2002 proxies ----
def bond(y, mat):
    y = y.dropna()
    p, out = y.shift(1), {}
    gap = pd.Series(y.index, y.index).diff().dt.days
    n = 2 * mat
    price = (p / y) * (1 - (1 + y / 2) ** -n) + (1 + y / 2) ** -n
    return (price - 1 + p * gap / 365).dropna()
cal = ff.index[(ff.index >= "1977-02-15")]
mk = (ff["Mkt-RF"] + ff.RF).reindex(cal)
def onto(b):  # compound bond days that are not equity sessions into the next session
    lv = (1 + b).cumprod()
    return lv.reindex(lv.index.union(cal)).ffill().reindex(cal).pct_change()
b10, b30 = onto(bond(fred("DGS10"), 8.5)), onto(bond(fred("DGS30"), 25))
def pxs(sers):
    out = {}
    for s, x in zip(M.SYMBOLS, sers):
        lv = 100 * (1 + x.fillna(0)).cumprod()
        out[s] = {d.date(): (v, v, v) for d, v in lv.items()}
    return out
chk = pd.DataFrame({"mk": mk, "SPY": r.SPY, "b10": b10, "IEF": r.IEF, "b30": b30, "TLT": r.TLT})["2006-03":"2026-10"].dropna()
R["proxy_check"] = {f"{a}/{b}": dict(corr=round(float(chk[a].corr(chk[b])), 3), mean_diff_bp_day=round(1e4 * float((chk[a] - chk[b]).mean()), 2), vol_ratio=round(float(chk[a].std() / chk[b].std()), 2)) for a, b in (("mk", "SPY"), ("b10", "IEF"), ("b30", "TLT"))}
keep = M.WARMUP
M.WARMUP = dt.date(1977, 3, 1)
sub = lambda x: x[:"2002-07-31"]  # noqa: E731
v0, vw, vr = run(pxs([sub(mk), sub(b10), sub(b30)]))
M.WARMUP = keep
y = tb.reindex(vw.index.union(tb.index)).ffill().shift(1).reindex(vw.index)
R["V"] = {}
v = v0[["rebA", "tlt"]].copy()
v["tlt_tbill"] = v.tlt + vw.tlt * (.04 / 252 - y * pd.Series(vw.index, vw.index).diff().dt.days / 365)
for a, b in (("1980-01", "2002-07"), ("1980-01", "1995-05"), ("1995-06", "2002-07"), ("1980-01", "1996-12")):
    R["V"][f"{a}..{b}"] = {"Rebalancing A": metr(cut(v.rebA, a, b)), "TLT (4 % fest)": metr(cut(v.tlt, a, b)), "TLT (T-Bill)": metr(cut(v.tlt_tbill, a, b))}
json.dump(R, open(OUT, "w"), indent=1, ensure_ascii=False)
bk["K0"].to_csv(OUT.replace(".json", "_daily_K0.csv"))
