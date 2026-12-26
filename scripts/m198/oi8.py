"""M19.72-75. Binance ALGOUSDT open contracts. Explicit archive acquisition only."""
from pathlib import Path
import csv, sys
from concurrent.futures import ThreadPoolExecutor

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(SCRIPTS/'m19'), str(SCRIPTS/'m194'/'context')]
from ledger import guard
from context import MIN, FIRST, END, day, oi_data, fetch, verify

OFFSETS = (-5, 115, 235, 295, 355, 415)
CACHE = Path('/tmp/m194ctx')


def dates(times):
    guard(*times)
    if not times or len(times) != len(set(times)):
        raise ValueError('empty or duplicate signals')
    if any(t % (15*MIN) or t-5*MIN < FIRST or t+415*MIN >= END for t in times):
        raise ValueError('signal outside historical grid')
    return sorted({day(t+m*MIN) for t in times for m in OFFSETS})


def series(times, cache=CACHE):
    times = list(times)
    oi = oi_data(cache, dates(times))
    return {t:[oi[t+m*MIN] for m in OFFSETS] for t in times}


if __name__ == '__main__':
    guard()
    with (SCRIPTS/'m197'/'signals.csv').open() as f:
        baseline = {int(row['signal']):float(row['oi']) for row in csv.DictReader(f)}
    CACHE.mkdir(exist_ok=True, parents=True)
    jobs = [(CACHE,'metrics',d) for d in dates(baseline)]
    print(len(jobs),'days, missing', [d for _,_,d in jobs if not (CACHE/f'metrics-{d}.zip').exists()],flush=True)
    with ThreadPoolExecutor(6) as pool:
        if not all(pool.map(fetch,jobs)) or not all(pool.map(verify,jobs)):
            raise ValueError('incomplete archives')
    values = series(baseline)
    if len(values)!=123 or any(v[2]/v[0]-1!=baseline[t] for t,v in values.items()):
        raise ValueError('M19.64 mismatch')
    print(len(values), 'signals', len({t+m*MIN for t in baseline for m in OFFSETS}), 'unique observations')
