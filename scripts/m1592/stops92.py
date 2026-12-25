"""M15.92 step 1: measured stop fills from public aggTrades. Plan in the README.

Usage: python stops92.py DAYS RAW1580 OUT.csv
"""
import csv, io, sys, urllib.error, urllib.parse, urllib.request, zipfile, time
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, '../m1590')
from common90 import *

DELAYS = (.5, 2, 10, 60)

def stop_level(e, bp, hour):
    """Stop price known at the start of `hour`, same cap as engine80.simulate."""
    s, fee = e.side, bp / 1e4
    credit = -s * e.fund[:hour + 1].sum()
    cap = max(.9, (.9 + fee - credit) / (1 - fee)) if s == 1 else min(1.1, max((1.1 - fee + credit) / (1 + fee), 0))
    return e.ohlc[0, 0] * cap

def trades(coin, day):
    if not '2021-12-01' <= day < '2026-12-01':
        raise ValueError(day)
    q = urllib.parse.quote(coin)
    url = f'https://data.binance.vision/data/futures/um/daily/aggTrades/{q}/{q}-aggTrades-{day}.zip'
    for i in range(4):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return zipfile.ZipFile(io.BytesIO(r.read()))
        except urllib.error.HTTPError as x:
            if x.code == 404: return None
        except Exception: pass
        time.sleep(1 + i)
    raise RuntimeError(url)

def fill(rows, side, level, start, need, delays=DELAYS):
    """rows: (ms, price, qty, buyer_is_maker) in time order from the stop hour on.

    `need` is the contract quantity to close. A short is closed by buying: only trades
    with an aggressive buyer count, and vice versa.
    """
    hit = next((i for i, r in enumerate(rows) if r[0] >= start and (r[1] >= level if side == -1 else r[1] <= level)), None)
    if hit is None: return None
    t, out = rows[hit][0], {}
    for d in delays:
        paid = got = 0.
        for ms, p, q, maker in rows[hit:]:
            if ms < t + d * 1000 or maker == (side == -1): continue
            use = min(q, need - got); paid += use * p; got += use
            if got >= need * (1 - 1e-12): break
        out[d] = paid / got if got >= need * (1 - 1e-9) else np.nan
    return t, rows[hit][1], out

def measure(job):
    e, hour, level = job
    base = pd.Timestamp(e.day) + pd.Timedelta(hours=hour); start = int(base.timestamp() * 1000)
    rows, stop = [], start + 7200000
    for day in sorted({str(base.date()), str((base + pd.Timedelta(hours=2)).date())}):
        z = trades(e.coin, day)
        if z is None: continue
        with z.open(z.namelist()[0]) as f:
            for r in csv.reader(io.TextIOWrapper(f)):
                if not r[0].isdigit(): continue
                ms = int(r[5])
                if ms >= stop: break
                if ms >= start: rows.append((ms, float(r[1]), float(r[2]), r[6].lower() == 'true'))
    res = fill(rows, e.side, level, start, BASE / e.ohlc[0, 0]) if rows else None
    out = dict(coin=e.coin, day=e.day, side=e.side, hour=hour, level=level, open=e.ohlc[hour, 0], trades=len(rows))
    if res:
        out.update(trigger_ms=res[0], trigger=res[1], **{f'fill_{d}': p for d, p in res[2].items()})
    return out

if __name__ == '__main__':
    days, core, _ = setup(sys.argv[1], sys.argv[2])
    jobs = []
    for e in core:
        r = plain(e, 7, 0)
        if r['reason'] == 'stop': jobs.append((e, r['hour'], stop_level(e, 7, r['hour'])))
    print(len(jobs), 'stops', flush=True)
    with ThreadPoolExecutor(6) as pool:
        x = pd.DataFrame(list(pool.map(measure, jobs)))
    x.to_csv(sys.argv[3], index=False, float_format='%.10g'); print(x.isna().sum().to_dict())
