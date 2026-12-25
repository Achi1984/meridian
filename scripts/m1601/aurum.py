"""Frozen Meridian Aurum rule on hourly bid/ask bars. Offline only.

Bars: DataFrame indexed by hour (UTC) with o/h/l/c _bid and _ask, closed hours removed.
Results are fractions of the position notional; multiply by .4 for account percent.
"""
import numpy as np, pandas as pd

STOP, GOAL, PART, SHARE, EVEN = .015, .04, .01, .3, .015
# Rough average policy rate per year in percent, only for the financing estimate.
RATE = {2009: .2, 2010: .2, 2011: .1, 2012: .1, 2013: .1, 2014: .1, 2015: .1, 2016: .4, 2017: 1., 2018: 1.8, 2019: 2.2,
        2020: .4, 2021: .1, 2022: 1.7, 2023: 5., 2024: 5.1, 2025: 4.2, 2026: 3.6}


def signals(close):
    """+1 / -1 on the closed bar where the MACD crosses its signal line on the right side of zero."""
    ema = lambda x, n: x.ewm(span=n, adjust=False).mean()
    m = ema(close, 12) - ema(close, 26); s = ema(m, 9); d = m - s
    up, down = (d > 0) & (d.shift() <= 0) & (m > 0), (d < 0) & (d.shift() >= 0) & (m < 0)
    out = up.astype(int) - down.astype(int); out.iloc[:60] = 0
    return out, m, s


def nights(a, b):
    """Rollovers at 17:00 New York between two UTC times, Wednesday counted three times, no weekend."""
    x, y = (t.tz_localize('UTC').tz_convert('America/New_York') for t in (a, b))
    days = pd.date_range(x.normalize(), y.normalize(), freq='D'); n = 0
    for d in days:
        r = d + pd.Timedelta(hours=17)
        if x < r <= y and d.dayofweek < 5: n += 3 if d.dayofweek == 2 else 1
    return n


def simulate(p, hourly=True, spread=1., slip=0., start=None, end=None, sig=None):
    """hourly=True: partial close and break-even are checked at the full hour, as the agent does."""
    mid = {k: ((p[k + '_bid'] + p[k + '_ask']) / 2).to_numpy() for k in 'ohlc'}
    half = {k: ((p[k + '_ask'] - p[k + '_bid']) / 2 * spread).to_numpy() for k in 'ohlc'}
    sig = (signals(pd.Series(mid['c']))[0] if sig is None else pd.Series(sig)).to_numpy()
    t = p.index; rows, i, n = [], 1, len(p)
    while i < n:
        s = sig[i - 1]
        if not s or (start is not None and t[i] < start) or (end is not None and t[i] >= end): i += 1; continue
        entry = (mid['o'][i] + s * half['o'][i]) * (1 + s * slip)
        out = lambda k, j: mid[k][j] - s * half[k][j]                     # price at which the position can be closed
        gain = lambda x: s * (x / entry - 1)
        stop, left, got, even, part, sold = -STOP, 1., 0., False, False, None
        for j in range(i, n):
            if j > i:
                g = gain(out('o', j))
                if g <= stop: got += left * (gain(out('o', j) * (1 - s * slip))); why = 'break-even' if even else 'stop'; break
                if g >= GOAL: got += left * g; why = 'goal'; break
                if hourly:
                    if g >= PART and not part: got += SHARE * gain(out('o', j) * (1 - s * slip)); left -= SHARE; part, sold = True, t[j]
                    if g >= EVEN and not even: stop, even = 0., True
            best, worst = (gain(out('h', j)), gain(out('l', j))) if s == 1 else (gain(out('l', j)), gain(out('h', j)))
            if worst <= stop: got += left * (stop - slip); why = 'break-even' if even else 'stop'; break
            if not hourly:
                if best >= PART and not part: got += SHARE * PART; left -= SHARE; part, sold = True, t[j]
                fresh = best >= EVEN and not even
                if fresh: stop, even = 0., True
            if best >= GOAL: got += left * GOAL; why = 'goal'; break
            # A close behind the entry proves that the new break-even stop was hit in this bar.
            if not hourly and fresh and gain(out('c', j)) <= 0: got += left * -slip; why = 'break-even'; break
        else: break                                                       # still open at the end of the data
        k = nights(t[i], t[j]); r = RATE[t[i].year]
        held = k if sold is None else SHARE * nights(t[i], sold) + (1 - SHARE) * k      # sold part pays no further nights
        fin = held * (-(r + 2.5) if s == 1 else (r - 2.5)) / 36000
        rows.append(dict(entry_time=t[i], exit_time=t[j], side=int(s), entry=entry, gross=got, nights=k, financing=fin, net=got + fin, reason=why, partial=part))
        i = j + 1 if why != 'open' else n
    return pd.DataFrame(rows)


def stats(z):
    g, l = z.net[z.net > 0].sum(), -z.net[z.net < 0].sum(); e = 40 * z.net.cumsum()
    return dict(n=len(z), account_pct=40 * z.net.sum(), mean_r=z.net.mean() / STOP, pf=g / l if l else np.nan, win=100 * (z.net > 0).mean(),
                dd=(np.maximum.accumulate(np.r_[0, e])[1:] - e).max())


def bound(z, seed=1601, weeks=8):
    """One-sided 5 % and 95 % bounds of the mean net per trade, circular eight-week blocks of entry weeks."""
    first = z.entry_time.min().to_period('W').start_time; w = ((z.entry_time - first).dt.days // 7).to_numpy(); n = w.max() + 1
    s, c = np.bincount(w, z.net, n), np.bincount(w, minlength=n)
    i = ((np.random.default_rng(seed).integers(n, size=(5000, -(-n // weeks), 1)) + np.arange(weeks)) % n).reshape(5000, -1)[:, :n]
    return np.percentile(s[i].sum(1) / np.maximum(c[i].sum(1), 1), [5, 95])
