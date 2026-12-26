"""M19.23 | Cross-venue next-open returns with a matched-day control."""
import csv
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
from zoneinfo import ZoneInfo
import numpy as np

HERE = Path(__file__).parent
STEP = 900_000
DAY = 96 * STEP
END = 1797811200000
LOCK = 1798758000000
DRAWS = 20000
BLOCK = 28
SEED = 2615


def guard(now=None):
    if now is None:
        now = datetime.now(ZoneInfo('Europe/Vienna'))
    if now.tzinfo is None or now.timestamp() * 1000 >= LOCK:
        raise ValueError('holdout locked')


def utc(year, month=1):
    return int(datetime(year, month, 1, tzinfo=timezone.utc).timestamp()*1000)


def panel(symbol, root):
    guard()
    first = utc(2025, 10) if symbol == 'ENA' else utc(2024)
    times = np.arange(first, END, STEP, dtype=np.int64)
    with (root / (symbol+'.json')).open() as f:
        b = json.load(f)['bars']
    if not np.array_equal([x['time'] for x in b], times):
        raise ValueError('OKX clock')
    prices = {'okx': np.array([x['open'] for x in b], float)}
    vol = {'okx': np.array([x['volume'] for x in b], float)}
    shocks = {'okx': flags(vol['okx'])}
    for market in ('spot', 'perp'):
        guard()
        with np.load(root / f'{symbol}_{market}.npz', allow_pickle=False) as data:
            valid = data['time'] >= first
            if not np.array_equal(data['time'][valid], times):
                raise ValueError('Binance clock')
            prices[market] = data['open'][valid].astype(float)
            vol[market] = data['volume'][valid]
            shocks[market] = flags(vol[market])
    for k, x in prices.items():
        if x.shape != times.shape or shocks[k].shape != times.shape or not np.all(np.isfinite(x) & (x > 0)):
            raise ValueError(k)
    return times, prices, shocks, vol


def flags(v):
    v = np.asarray(v, dtype=float)
    if v.ndim != 1 or len(v) < 97 or not np.all(np.isfinite(v) & (v >= 0)):
        raise ValueError('invalid volume')
    med = np.median(np.lib.stride_tricks.sliding_window_view(v[:-1], 96), axis=1)
    if (med <= 0).any():
        raise ValueError('invalid median')
    return np.r_[np.zeros(96, bool), v[96:] >= med*1.5]


def samples(t, price, high_source, high_target, lo, hi, h, volumes=None):
    # i is the entry bar. Signals at i-1 use only completed bars.
    if not (len(t) == len(price) == len(high_source) == len(high_target)):
        raise ValueError('misaligned')
    i = np.arange(97, len(t)-h)
    i = i[(t[i] >= lo) & (t[i+h] < hi) & ~high_target[i-1]]
    if volumes is not None:
        source, target = volumes
        bad = np.r_[0, np.cumsum((source <= 0) | (target <= 0))]
        i = i[(bad[i] == bad[i-97]) & (target[i] > 0) & (target[i+h] > 0)]
    return ((t[i]-lo)//DAY, high_source[i-1], (price[i+h]/price[i]-1)*10000)


def paired(days, high, ret, n):
    def group(mask):
        count = np.bincount(days[mask], minlength=n)
        return count, np.bincount(days[mask], weights=ret[mask], minlength=n) / np.maximum(count, 1)
    na, a = group(high)
    nb, b = group(~high)
    ok = (na > 0) & (nb > 0)
    return np.where(ok, a-b, 0), ok


def bootstrap(delta, matched, draws=DRAWS, block=BLOCK):
    n = len(delta)
    if n < block or matched.sum() < block:
        raise ValueError('short series')
    rng = np.random.default_rng(SEED)
    def prefix(x):
        return np.r_[0., np.cumsum(np.r_[x, x[:block]])]
    a, b = prefix(delta), prefix(matched)
    start = rng.integers(0, n, size=(draws, (n+block-1)//block))
    end = start + block
    end[:, -1] -= start.shape[1] * block - n
    values = (a[end]-a[start]).sum(axis=1)
    counts = (b[end]-b[start]).sum(axis=1)
    if not np.all(counts > 0):
        raise ValueError('empty resample')
    observed = delta.sum()/matched.sum()
    rep = values / counts
    p = (1 + np.sum(np.abs(rep-observed) >= abs(observed))) / (draws+1)
    return observed, *np.quantile(rep, [.025,.975]), p


def holm(p):
    p = np.asarray(p)
    order = np.argsort(p)
    corrected = np.empty(len(p), float)
    corrected[order] = np.minimum(1, np.maximum.accumulate(p[order]*np.arange(len(p), 0, -1)))
    return corrected


def run(root, dest):
    guard()
    rows = []
    for symbol in ('ALGO','ETH','ENA'):
        t, prices, high, volumes = panel(symbol, root)
        for other in ('spot', 'perp'):
            for source, target in ((other,'okx'), ('okx',other)):
                for h in (1,4,16):
                    for y in (2024,2025,2026,'all'):
                        guard()
                        lo = t[0] if y == 'all' else max(t[0], utc(y))
                        hi = END if y == 'all' else min(utc(y+1), END)
                        if lo >= hi:
                            continue
                        days, shock, r = samples(t, prices[target], high[source], high[target], lo, hi, h, (volumes[source], volumes[target]))
                        d, ok = paired(days, shock, r, (hi-lo)//DAY)
                        observed, lower, upper, p = bootstrap(d, ok)
                        a, b = r[shock], r[~shock]
                        rows.append(dict(symbol=symbol, source=source, target=target,
                            minutes=h*15, year=y, shock_n=len(a), normal_n=len(b),
                            shock_bp=a.mean(), normal_bp=b.mean(), raw_diff_bp=a.mean()-b.mean(),
                            shock_median_bp=np.median(a), positive_pct=100*(a>0).mean(),
                            shock_abs_bp=np.abs(a).mean(), normal_abs_bp=np.abs(b).mean(),
                            days=int(ok.sum()), paired_bp=observed, low_bp=lower, high_bp=upper, p=p))
    if len(rows) != 132:
        raise ValueError('test family')
    for row, adj in zip(rows, holm([x['p'] for x in rows] + [1.0]*12)[:len(rows)], strict=True):
        row['holm144'] = adj
        for key, value in row.items():
            if isinstance(value, (float,np.floating)):
                if not np.isfinite(value):
                    raise ValueError(key)
                row[key] = round(float(value), 7)
    guard()
    with dest.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


if __name__ == '__main__':
    run(Path(sys.argv[1]), HERE/'shocks.csv')
