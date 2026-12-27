"""Independent, historical M19.183 rotation reconstruction for archive v2 only.

No market data are stored here. Inputs are bound to the private November cut.
The five output fields are entry UTC ms, symbol, entry open, exit open 24h
later and net funding paid by one long unit, before fees.
"""
import csv
import hashlib
import io
import json
import math
from fractions import Fraction
from pathlib import Path
from zipfile import ZipFile

import numpy as np

FIRST = 1640995200000
SWITCH = 1704067200000
STOP = 1796083200000
Q = 900000
DAY = 86400000
UNIVERSE = ('ADA', 'DOGE', 'ETH', 'SOL', 'XRP')
PIN = '38dfe7e84ad26a89ca4585f2bc28629bb194815fd88d1cba71cc16953bf67690'


def _bytes(root, path, digest):
    candidate = root / path
    if candidate.is_symlink() or root not in candidate.resolve().parents:
        raise ValueError('unsafe path')
    data = candidate.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError('different snapshot: ' + path)
    return data


def _csv_blocks(files, read, prefix):
    for name in sorted(files):
        if not name.endswith('.zip') or not Path(name).name.removeprefix('perp-').startswith(prefix):
            continue
        with ZipFile(io.BytesIO(read(name))) as packed:
            member, = packed.namelist()
            with packed.open(member) as f:
                for row in csv.reader(io.TextIOWrapper(f, encoding='utf-8-sig')):
                    if row[0] not in ('open_time', 'calc_time'):
                        yield row


def _phase_days(symbol, early, files, read):
    values = []
    if early:
        for i, row in enumerate(_csv_blocks(files, read, symbol+'USDT-1d-')):
            t = FIRST + i*DAY
            if int(row[0]) != t or int(row[6]) != t + DAY - 1 or t >= SWITCH:
                raise ValueError('phase day')
            values.append(math.log(float(row[4])/float(row[1])))
    else:
        with np.load(io.BytesIO(read(f'm193/{symbol}_perp.npz')), allow_pickle=False) as bars:
            if not np.array_equal(bars['time'], np.arange(SWITCH, STOP, Q)):
                raise ValueError('phase quarter')
            for opened, closed in zip(bars['open'][::96], bars['close'][95::96], strict=True):
                values.append(math.log(float(closed)/float(opened)))
    return values


def _prices(symbol, early, files, read):
    if early:
        raw = _csv_blocks(files, read, symbol+'USDT-15m-')
        bars = sorted((int(r[0]), float(r[1]), float(r[2]), float(r[4])) for r in raw)
        settlements = _csv_blocks(files, read, symbol+'USDT-fundingRate-')
        rates = {}
        last = FIRST - 32*Q
        for row in settlements:
            stamp, hours = map(int, row[:2])
            slot = stamp - stamp % Q
            # Single published interval-label anomaly documented in historical185.py.
            if (symbol, stamp, hours) == ('SOL', 1668052800011, 2):
                hours = 4
            if hours not in (2, 4, 8) or slot != last + hours*4*Q or stamp-slot >= 1000:
                raise ValueError('funding gap')
            rates[slot] = float(row[2])
            last = slot
        if last != SWITCH - 32*Q:
            raise ValueError('funding end')
        return bars, rates
    folder = 'm193' if symbol == 'ETH' else 'm195transfer'
    panel = json.loads(read(f'{folder}/{symbol}.json'))
    rates = {int(t): value for t, value in panel['rates'].items()}
    if sorted(rates) != list(range(SWITCH, STOP, 32*Q)):
        raise ValueError('funding grid')
    return [(b['time'], b['open'], b['high'], b['close']) for b in panel['bars']], rates


def _market(symbol, early, files, read):
    bars, rates = _prices(symbol, early, files, read)
    start, stop = (FIRST, SWITCH) if early else (SWITCH, STOP)
    if [v[0] for v in bars] != list(range(start, stop, Q)):
        raise ValueError('market grid')
    days = []
    for pos in range(0, len(bars), 96):
        day = bars[pos:pos+96]
        high = max(v[2] for v in day)
        intraday = tuple(op*rates[t] for t, op, _, _ in day[1:] if t in rates)
        days.append((Fraction(str(high)), Fraction(str(day[-1][3])), day[1][1],
                     day[0][1]*rates[day[0][0]], intraday))
    return days


def _select(markets, i, history):
    magnitude = math.hypot(*history)
    strength = math.fsum(history)/magnitude if magnitude else 0
    if strength <= -1:
        return None
    best, winner = 0, None
    for symbol in UNIVERSE:
        days = markets[symbol]
        close = days[i-1][1]
        baseline = days[i-21:i-1]
        if strength >= 1:
            score = close/max(bar[0] for bar in baseline)
            if score <= 1:
                continue
        else:
            # n*sum(x^2)-sum(x)^2 = n^2 times population variance.
            total = sum(v[1] for v in baseline)
            spread = total - 20*close
            if spread <= 0:
                continue
            dispersion = 20*sum(v[1]**2 for v in baseline) - total**2
            if not dispersion or spread**2 <= 4*dispersion:
                continue
            score = spread**2 / dispersion
        if score > best:
            best, winner = score, symbol
    return winner


def rotation(root: Path, early: bool):
    if type(early) is not bool:
        raise ValueError('historical window required')
    root = Path(root).resolve()
    index = json.loads(_bytes(root, 'archive_manifest.json', PIN))
    files = {r['source']:r['extract_sha256'] for r in index['files']}
    def read(name):
        return _bytes(root, name, files[name])

    start, stop = (FIRST, SWITCH) if early else (SWITCH, STOP)
    phase = [_phase_days(s, early, files, read) for s in ('BTC', 'ETH')]
    combined = [(b+e)/2 for b,e in zip(*phase, strict=True)]
    if len(combined)*DAY != stop-start:
        raise ValueError('phase length')
    markets = {s:_market(s, early, files, read) for s in UNIVERSE}
    events = []
    for i in range(28, len(combined)-1):
        symbol = _select(markets, i, combined[i-28:i])
        if symbol is None:
            continue
        current, following = markets[symbol][i:i+2]
        # At 00:15 the current midnight is past and the next midnight is held.
        paid = math.fsum((*current[4], following[3]))
        events.append((start + i*DAY + Q, symbol, current[2], following[2], paid))
    return events
