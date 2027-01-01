"""WT31–35. UTC 15m grids, direct liquidation samples, no inferred events."""
import csv
import gzip
import json
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO, TextIOWrapper
from pathlib import Path

parent = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(parent/'wt30' if (parent/'wt30').exists() else parent))
import futures as f
from archive96 import download

COINS = (*f.COINS, 'ALGO', 'WLD', 'DOT')
START, END, BAR, COUNT = f.START, f.END, f.BAR, f.COUNT
ERRORS = (RuntimeError, ValueError, KeyError, TypeError, IndexError, OSError,
          EOFError, csv.Error, zipfile.BadZipFile)


def _events(records, symbol, day):
    # Reuse WT30 identity, trading-day, side and notional validation.
    rows = list(records)
    f._pressure(rows, symbol, day)
    out = {}
    for row in rows:
        t = int(row['timestamp']) // 1000
        received = int(row['local_timestamp']) // 1000
        i = f._index(t)
        if i == f._index(received):
            out.setdefault(i, []).append((t // 1000, {'buy': 1, 'sell': -1}[row['side']]))
    return out


def _sample(task):
    s, day = task
    symbol = s+'USDT'
    date = datetime.fromtimestamp(day/1000, timezone.utc).strftime('%Y/%m/%d')
    url = f'https://datasets.tardis.dev/v1/binance-futures/liquidations/{date}/{symbol}.csv.gz'
    try:
        raw = download(url)
        with gzip.GzipFile(fileobj=BytesIO(raw)) as stream:
            events = _events(csv.DictReader(TextIOWrapper(stream, encoding='utf-8-sig')),
                             symbol, day)
        return s, events, url, sha256(raw).hexdigest(), None
    except ERRORS as exc:
        return s, {}, url, None, str(exc)


def get(with_oi=False, manifest='sources.json'):
    """Only available markets are returned. Empty event keys are unknown."""
    data, rates, gaps, sources, failures = {}, {}, {}, {}, {}
    with ThreadPoolExecutor(4) as pool:
        jobs = {s: pool.submit(f._market, s) for s in COINS}
        for s, job in jobs.items():
            try:
                data[s], rates[s], gaps[s], files = job.result()
            except ERRORS as exc:
                if s in f.COINS:
                    raise
                failures[s] = str(exc)
                print('WT60 excluded market', s, str(exc), flush=True)
                continue
            sources.update(files)
            print('WT60', s, len(data[s]), 'bars', len(rates[s]), 'settlements',
                  sorted(gaps[s]), 'gaps', flush=True)
    oi = {s: {} for s in data}
    events = {s: {} for s in data}
    alts = sorted(set(data)-{'BTC'})
    sample_counts = {s: 0 for s in alts}
    tasks = [(s, f.stamp(y,m)) for y,m in f.MONTHS[1:-1] for s in alts]
    with ThreadPoolExecutor(4) as pool:
        for s, values, url, digest, failure in pool.map(_sample, tasks):
            if digest:
                events[s].update(values)
                sources[url] = digest
                sample_counts[s] += 1
            else:
                failures[url] = failure
    event_counts = {s: sum(map(len, events[s].values())) for s in alts}
    print('WT60 sampled days', sample_counts, 'messages', event_counts, flush=True)
    if with_oi:
        tasks = ((s,day) for day in range(START,END,96*BAR) for s in alts)
        with ThreadPoolExecutor(8) as pool:
            for s, values, files, failed in pool.map(f._daily, tasks):
                oi[s].update(values)
                sources.update(files)
                if failed:
                    failures[failed[0]] = failed[1]
    counts = {s: len(oi[s]) for s in alts}
    print('WT60 OI counts', counts, 'total exclusions', len(failures), flush=True)
    if manifest:
        Path(manifest).write_text(json.dumps(dict(start=START, end_exclusive=END,
            sources=sources, missing={s:sorted(v) for s,v in gaps.items()},
            failures=failures, oi_requested=with_oi, oi_counts=counts,
            sampled_days=sample_counts, messages=event_counts), indent=2, sort_keys=True)+'\n')
    return data, rates, gaps, oi, events
