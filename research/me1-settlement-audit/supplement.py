"""Checks added AFTER seeing the first results (deviation from PROTOCOL.md). Usage: as audit.py"""
import runpy
import sys

g = runpy.run_path(sys.path[0] + "/audit.py")
M, run, pxs, metr, cut, contrast, tau, nw = (g[k] for k in ("M", "run", "pxs", "metr", "cut", "contrast", "tau", "nw"))
import datetime as dt  # noqa: E402

print("1 Do the proxies reproduce ME1 where the ETFs exist? 2006-03..2026-10")
M.WARMUP = dt.date(2006, 2, 13)
end = "2025-12-31"  # the bot calendar demands complete sessions from 2026
p, _, _ = run(pxs([x["2006-02-10":end] for x in (g["mk"], g["b10"], g["b30"])]))
for c in ("rebA", "tlt"):
    a, b = cut(p[c], "2006-04", "2025-12"), cut(g["k0"][c], "2006-04", "2025-12")
    print(c, "proxy", metr(a), "\n     ETF", metr(b), "\n     corr", round(a.corr(b), 3))
print("mixed: French market with ETF bond / SPY with FRED bond")
r = g["r"]
for nm, s in (("French+IEF", (g["mk"], r.IEF, r.TLT)), ("SPY+FRED", (r.SPY, g["b10"], g["b30"]))):
    q, _, _ = run(pxs([x["2006-02-10":end] for x in s]))
    print(nm, metr(cut(q.rebA, "2006-04", "2025-12")))
print("2 V, Schwelle und Kalender getrennt (brutto, bp je Monat)")
vw, vr = g["vw"], g["vr"]
for leg in ("thr", "cal"):
    x = (vw[leg] * (vr.SPY - vr.IEF))
    for a, b in (("1980-01", "1996-12"), ("1997-01", "2002-07")):
        m = cut(x, a, b).groupby(lambda d: (d.year, d.month)).sum() * 1e4
        print(leg, a, b, round(m.mean(), 1), "t", round(nw(m), 2))
print("3 Study window moved one day later under T+1 ([-8,-3])")
w = g["dec"].W - g["dec"].L
for a, b in (("2024-06", "2025-12"), ("2026-01", "2026-10"), ("2024-06", "2026-10")):
    x = cut(w, a, b); t = tau(x.index); i = x[(t >= -8) & (t <= -3)]
    print(a, b, round(1e4 * i.mean(), 1), "bp/day t", round(nw(i, 5), 2), "n", len(i))
print("4 E ohne 2008, K1 Buch B")
b = g["bk"]["K1"].B; b = cut(b, "2003-01", "2026-11")
print(metr(b[b.index.year != 2008]))
c = g["bk"]["K1"].rebB; c = cut(c, "2003-01", "2026-11"); print("rebB", metr(c[c.index.year != 2008]))
print("5 V, TLT-Näherung nur bis 01.2002 (amtliche 30-Jahres-Reihe danach ausgesetzt)")
for c in ("tlt", "tlt_tbill"):
    print(c, metr(cut(g["v"][c], "1980-01", "2002-01")))
