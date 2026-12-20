"""BTC-USDT-SWAP research only. Never infer trade side or fill tape gaps."""
import csv
import math
import re
import time
from collections import defaultdict

import l2_archive as archive
from l2_archive import BAR, DAY, MARKET

OFFSET = 8 * 3600000
BUCKETS = 50
VERSION = 'btc-taker-15m-50-v1'


def amihud(bars):
    """Mean absolute close return / USDT turnover, using a seed close.

    OKX SWAP candle volume is contracts. Without quote turnover the proxy
    is size in BTC (0.01 BTC per contract) times the ending price.
    """
    if len(bars) < 2:
        return None
    values = []
    for prev, cur in zip(bars, bars[1:]):
        p, q, size = prev['close'], cur['close'], cur['volume']
        if not all(math.isfinite(x) and x > 0 for x in (p, q, size)):
            return None
        volume = cur.get('quote_volume', size * .01 * q)
        if not math.isfinite(volume) or volume <= 0:
            return None
        value = abs(q / p - 1) / volume
        if not math.isfinite(value):
            return None
        values.append(value)
    return math.fsum(values) / len(values)


def _metrics(sizes, n=BUCKETS):
    """Signed integer lot sizes in tape order. Split even a multi-bucket print.

    Scale each lot by n, so each bucket has integer width equal to the
    unscaled total. This avoids rounding partial fills at entropy boundaries.
    """
    total = sum(map(abs, sizes))
    if n < 1 or len(sizes) < n or not all(sizes):
        raise ValueError('insufficient_tape')
    used = net = absolute = 0
    counts = [0] * 4
    for size in sizes:
        left = abs(size) * n
        while left:
            take = min(left, total - used)
            left -= take
            used += take
            net += take if size > 0 else -take
            if used == total:
                absolute += abs(net)
                index = min(3, (2 * net) // total + 2)
                counts[index] += 1
                used = net = 0
    entropy = -sum(c / n * math.log2(c / n) for c in counts if c)
    return dict(vpin=absolute / (n * total), entropy=entropy, classes=counts)


def _read(member, end, times):
    """Only keep target 15m windows. Sort on time and numeric trade ID."""
    rows = csv.reader(line.decode('utf-8-sig') for line in archive._lines(member, end))
    names = [re.sub('[^a-z]', '', col.lower()) for col in next(rows)]

    def column(*keys):
        return next(names.index(key) for key in keys if key in names)

    inst = column('instid', 'instrumentid', 'symbol', 'instrument', 'instrumentname')
    ts = column('ts', 'timestamp', 'time', 'createdtime', 'filltime')
    side = column('side', 'direction', 'takerside')
    qty = column('sz', 'size', 'fillsz', 'quantity')
    ident = column('tradeid', 'id')
    windows = {at: [] for at in times}
    count = 0
    for row in rows:
        t = int(row[ts])
        at = t - t % BAR + BAR
        if at not in windows:
            continue
        if row[inst] != MARKET or row[side] not in ('buy', 'sell'):
            raise ValueError('trade_identity')
        if not re.fullmatch(r'[0-9]{1,14}(?:\.[0-9]{1,8})?', row[qty]):
            raise ValueError('contract_format')
        whole, _, frac = row[qty].partition('.')
        units = int(whole + frac.ljust(8, '0'))
        if units <= 0 or not row[ident].isdigit():
            raise ValueError('trade_format')
        count += 1
        if count > 1000000:
            raise ValueError('trade_limit')
        windows[at].append((t, int(row[ident]), units if row[side] == 'buy' else -units))

    out = {}
    for at, trades in windows.items():
        archive._deadline(end)
        if len(trades) < BUCKETS:
            continue
        trades.sort()
        if len({r[1] for r in trades}) != len(trades):
            continue
        previous = at - BAR
        for t, _, _ in trades:
            if t - previous > 60000:
                break
            previous = t
        else:
            if at - previous <= 60000:
                result = _metrics([x[2] for x in trades])
                result.update(version=VERSION, at=at, first_ms=trades[0][0],
                              last_ms=previous, prints=len(trades),
                              contracts=sum(abs(x[2]) for x in trades) / 10**8)
                out[str(at)] = result
    return out


def _valid(row, at):
    if not isinstance(row, dict) or row.get('version') != VERSION or row.get('at') != at:
        return False
    if not all(type(row.get(key)) is int for key in ('first_ms', 'last_ms', 'prints')):
        return False
    if not all(type(row.get(key)) in (int, float) and math.isfinite(row[key])
               for key in ('vpin', 'entropy', 'contracts')):
        return False
    return (at - BAR <= row['first_ms'] <= at - BAR + 60000
            and at - 60000 <= row['last_ms'] < at
            and row['prints'] >= BUCKETS and row['contracts'] > 0
            and 0 <= row['vpin'] <= 1 and 0 <= row['entropy'] <= 2)


def refresh(times, prior):
    """Retain valid rows, attempt up to two public trade archives per run.

    Missing keys always mean unavailable. Rotate the first attempted day to
    prevent one broken archive from permanently blocking later windows.
    """
    windows = defaultdict(list)
    result = {}
    for at in sorted(set(times)):
        if type(at) is not int or at < BAR or at % BAR:
            raise ValueError('invalid_flow_decision')
        row = prior.get(str(at))
        if _valid(row, at):
            result[str(at)] = row
        else:
            day = (at - BAR + OFFSET) // DAY * DAY - OFFSET
            windows[day].append(at)
    if not windows:
        return result
    days = sorted(windows)
    start = int(time.time() // 86400) % len(days)
    end = time.monotonic() + 85
    for day in (days[start:] + days[:start])[:2]:
        if time.monotonic() >= end:
            break
        try:
            entry = archive._file(1, day)
            with archive._stream(entry, end) as member:
                data = _read(member, end, windows[day])
            for row in data.values():
                row['archive'] = entry['filename']
            result.update(data)
        except Exception as exc:
            print('LS15 archive unavailable', day, type(exc).__name__)
    return result
