"""M20.71–75. Offline Pearson correlations from completed UTC spot days only."""
from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO
from math import isfinite
from pathlib import Path
from statistics import correlation, StatisticsError
from zipfile import ZipFile

DAY = 86400000
BAR = 900000
START = 1643414400000  # 29 Jan 2022
END = 1796083200000    # 01 Dec 2026 exclusive
LONGS = ('ADA', 'DOGE', 'ETH', 'SOL', 'XRP')


def _source(root, symbol, month):
    if symbol == 'ALGO':
        folder = 'm194/cache'
    elif month < '2024-01':
        folder = 'm19205'
    else:
        folder = 'm193/cache' if symbol == 'ETH' else 'm195transfer/cache'
    return root / folder / f'spot-{symbol}USDT-15m-{month}.zip'


def _read(path, month):
    """Missing archives are unknown. Reject any corrupt or ambiguous archive."""
    checksum = path.with_suffix('.zip.CHECKSUM')
    if not path.exists() or not checksum.exists():
        return {}
    raw = path.read_bytes()
    if checksum.read_text().split()[:1] != [sha256(raw).hexdigest()]:
        raise ValueError(f'checksum {path.name}')
    values = {}
    seen = set()
    with ZipFile(BytesIO(raw)) as archive:
        member, = archive.namelist()
        for row in archive.read(member).splitlines():
            t = int(row.split(b',', 1)[0])
            k = 1000 if t >= 10**15 else 1
            if t % (DAY*k) != (DAY-BAR)*k:
                continue
            at = t//k
            if at >= END or datetime.fromtimestamp(at/1000,timezone.utc).strftime('%Y-%m') != month:
                raise ValueError('wrong day')
            day = at//DAY
            if day in seen:
                raise ValueError('duplicate day')
            seen.add(day)
            fields = row.split(b',')
            close, volume = map(float, fields[4:6])
            if (int(fields[6])+1 == t+BAR*k and 0 < close < float('inf')
                    and 0 < volume < float('inf')):
                values[day] = close
    return values


def estimate(left, right, day):
    """Day D uses closes D-64 through D-1, creating exactly 63 returns."""
    def changes(data):
        return [data[d]/data[d-1]-1 for d in range(day-63,day)]
    try:
        result = correlation(changes(left),changes(right))
    except (KeyError, StatisticsError):
        return None
    return result if isfinite(result) else None


def build(root):
    root = Path(root)
    prices = {}
    for symbol in ('ALGO', *LONGS):
        series = prices[symbol] = {}
        for y in range(2021,2027):
            for m in range(1,13):
                month = f'{y}-{m:02}'
                if '2021-11' <= month <= '2026-11':
                    series.update(_read(_source(root,symbol,month),month))

    def lookup(symbol, entry_ms):
        if type(entry_ms) is not int or not START <= entry_ms < END:
            raise ValueError('locked or invalid entry')
        if symbol not in LONGS:
            raise ValueError('unknown long')
        return estimate(prices['ALGO'],prices[symbol],entry_ms//DAY)
    return lookup


if __name__ == '__main__':
    import sys
    rho = build(Path(sys.argv[1]))
    for symbol in LONGS:
        values = [rho(symbol,t) for t in range(START,END,DAY)
                  if not 1704067200000 <= t < 1706486400000]
        print(symbol,len(values),values.count(None),sum(v is not None and v>=.8 for v in values))
