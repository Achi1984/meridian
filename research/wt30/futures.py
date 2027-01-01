"""WT01–05 + WT16–20. Read-only Binance USD-M archives for issue #3724.

All indices reference UTC 15m bar opens, index zero 2025-11-30.
OI is observed at the index timestamp, not necessarily published by then.
Use a lagged observation for an executable simulation. No liquidation proxy.
"""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
from math import isfinite
import os
from pathlib import Path
import sys
import zipfile

for root in Path(__file__).resolve().parents:
    if (root / 'scripts/basket96/archive96.py').is_file():
        sys.path[:0] = [str(root / 'scripts/basket96'), str(root / 'scripts/lab102')]
        break

from archive96 import BAR, BASE, candle, funding, ms, rows, source
from panel102 import MONTHS, gaps, stamp

COINS = ('BTC', 'SOL', 'HYPE', 'SUI')
START = stamp(2025, 11, 30)
END = stamp(2026, 12)
COUNT = (END - START) // BAR


def _index(t):
    return (t - START) // BAR


def _bar(row):
    checked = candle(row)
    buy = float(row[9])  # taker buy base volume, same units as column 5
    if not 0 <= buy <= checked['volume']:
        raise ValueError('invalid taker buy base volume')
    return tuple(checked[k] for k in ('open', 'high', 'low', 'close', 'volume')) + (buy,)


def _market(coin):
    symbol = coin + 'USDT'
    data, rates, grid, files = [], {}, {}, {}
    for (year, month), nxt in zip(MONTHS, MONTHS[1:]):
        lo, hi = stamp(year, month), stamp(*nxt)
        def url(kind):
            return source(symbol, month, kind).replace('-2026-', f'-{year}-')
        for row in rows(url('15m'), files):
            t = ms(row[0])
            if not lo <= t < hi:
                raise ValueError(f'{coin} candle outside month {t}')
            if t < START:
                continue
            if t != START + len(data)*BAR:
                raise ValueError(f'{coin} missing or duplicate candle {t}')
            data.append(_bar(row))
        for row in rows(url('fundingRate'), files):
            t, hours, rate = funding(row)
            if not lo <= t < hi or t in grid:
                raise ValueError(f'{coin} invalid settlement {t}')
            if t >= START:
                rates[_index(t)] = rate
                grid[t] = hours
    if len(data) != COUNT:
        raise ValueError(f'{coin} incomplete candles')
    missing = {_index(t) for t in gaps(grid, START, END)}
    return data, rates, missing, files


def _observations(records, symbol, day):
    header = next(records)
    at, name, oi = (header.index(k) for k in ('create_time', 'symbol', 'sum_open_interest'))
    result = {}
    for row in records:
        dt = datetime.fromisoformat(row[at].replace('Z', '+00:00'))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        t = int(dt.timestamp()*1000)
        if row[name] != symbol or not day <= t < day + 96*BAR:
            raise ValueError('wrong OI market or date')
        if dt.microsecond or t % BAR:
            continue
        value = float(row[oi])
        if _index(t) in result or not isfinite(value) or value <= 0:
            raise ValueError('ambiguous OI observation')
        result[_index(t)] = value
    return result


def _daily(task):
    coin, day = task
    symbol = coin + 'USDT'
    date = datetime.fromtimestamp(day/1000, timezone.utc).date()
    base = BASE.removesuffix('/monthly')
    url = f'{base}/daily/metrics/{symbol}/{symbol}-metrics-{date}.zip'
    files = {}
    try:
        values = _observations(rows(url, files), symbol, day)
        return coin, values, files, None
    except (ValueError, RuntimeError, StopIteration, IndexError, OSError, zipfile.BadZipFile) as exc:
        # Never backfill missing observations or accept a partly invalid day.
        return coin, {}, {}, (url, str(exc))


def get(with_oi=None, manifest=None):
    """Return OHLCV+buy, settlement rates, missing settlements, and optional OI.

    Enable daily archives for traded coins via WT_OI=1 or with_oi=True.
    BTC is only a trend reference. Missing rates must quarantine exposed
    trades. OI comparisons require both timestamps or must be skipped.
    """
    if with_oi is None:
        with_oi = os.getenv('WT_OI') == '1'
    data, rates, missing, sources = {}, {}, {}, {}
    oi = {s: {} for s in COINS}
    failures = []
    with ThreadPoolExecutor(4) as pool:
        for s, result in zip(COINS, pool.map(_market, COINS)):
            data[s], rates[s], missing[s], files = result
            sources.update(files)
            print(s, len(data[s]), 'bars', len(rates[s]), 'settlements',
                  sorted(missing[s]), 'gaps', flush=True)
    if with_oi:
        tasks = ((s, day) for day in range(START, END, 96*BAR) for s in COINS if s != 'BTC')
        with ThreadPoolExecutor(8) as pool:
            for s, values, files, failed in pool.map(_daily, tasks):
                oi[s].update(values)
                sources.update(files)
                if failed:
                    failures.append(failed)
        print('OI counts', {s: len(v) for s,v in oi.items()}, 'excluded days', len(failures))
    if manifest:
        Path(manifest).write_text(json.dumps(dict(start=START, end_exclusive=END,
            sources=sources, missing={s:sorted(v) for s,v in missing.items()},
            oi_requested=with_oi, oi_failures=failures, oi_counts={s:len(v) for s,v in oi.items()}),
            indent=2, sort_keys=True) + '\n')
    return data, rates, missing, oi


def _pressure(records, symbol, day):
    # Only observations both received and stamped in the same closed bar.
    out = {}
    seen = False
    for row in records:
        if row['symbol'] != symbol or row['exchange'] != 'binance-futures':
            raise ValueError('liquidation identity')
        t = int(row['timestamp']) // 1000
        received = int(row['local_timestamp']) // 1000
        if not day <= received < day+96*BAR:
            raise ValueError('liquidation date')
        seen = True
        if _index(t) != _index(received):
            continue
        sign = {'buy': 1, 'sell': -1}[row['side']]
        price, size = float(row['price']), float(row['amount'])
        if not (price > 0 and size > 0 and isfinite(price*size)):
            raise ValueError('liquidation notional')
        i = _index(t)
        out[i] = out.get(i, 0.) + sign*price*size
    if not seen:
        raise ValueError('no liquidation evidence')
    return out


def _sample(task):
    import csv
    import gzip
    from hashlib import sha256
    from io import BytesIO, TextIOWrapper
    from archive96 import download
    s, day = task
    symbol = s+'USDT'
    date = datetime.fromtimestamp(day/1000, timezone.utc).strftime('%Y/%m/%d')
    url = f'https://datasets.tardis.dev/v1/binance-futures/liquidations/{date}/{symbol}.csv.gz'
    try:
        raw = download(url)
        with gzip.GzipFile(fileobj=BytesIO(raw)) as stream:
            pressure = _pressure(csv.DictReader(TextIOWrapper(stream, encoding='utf-8-sig')),
                                 symbol, day)
        return s, pressure, url, sha256(raw).hexdigest(), None
    except (RuntimeError, ValueError, KeyError, TypeError, OSError, EOFError, csv.Error) as exc:
        return s, {}, url, None, str(exc)


def liquidations(manifest=None):
    """Direct Tardis 1st-of-month sample, USD-M signed reported notional.

    Use only bar i-1 at entry i. Positive means forced buys (short pressure).
    Absent keys never imply zero. This is not complete exchange coverage.
    """
    pressure = {s: {} for s in COINS}
    sources, excluded = {}, {}
    tasks = [(s, stamp(y,m)) for y,m in MONTHS[1:-1] for s in COINS if s!='BTC']
    with ThreadPoolExecutor(4) as pool:
        for s, values, url, digest, failure in pool.map(_sample, tasks):
            if digest:
                pressure[s].update(values)
                sources[url] = digest
            else:
                excluded[url] = failure
    print('liquidation samples', len(sources), 'excluded', len(excluded), flush=True)
    if manifest:
        Path(manifest).write_text(json.dumps(dict(sources=sources,excluded=excluded),
                                             indent=2,sort_keys=True)+'\n')
    return pressure
