"""NS01 #3957. Offline UTC coverage only. No prices exported."""
from datetime import datetime, timezone, timedelta
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile, BadZipFile
from math import isfinite
import calendar
import json

DAY = 1440
BEGIN = datetime(2022, 1, 1, tzinfo=timezone.utc)
END = BEGIN.replace(year=2027)
MINUTES = (END - BEGIN).days * DAY


def inspect_rows(rows, first, count, scale):
    seen = bytearray(count)
    short, empty = [], []
    previous = -1
    for line in rows:
        fields = line.rstrip().split(b',')
        stamp, price = int(fields[0]), float(fields[1])
        index, rest = divmod(stamp - first * scale, 60 * scale)
        if rest or not 0 <= index < count:
            raise ValueError('timestamp')
        if index <= previous:
            raise ValueError('duplicate or unordered')
        if len(fields) != 12:
            raise ValueError('schema')
        if int(fields[6]) != stamp + 60 * scale - 1:
            short.append(index)
        if int(fields[8]) == 0:
            empty.append(index)
        if not isfinite(price) or price <= 0:
            raise ValueError('open')
        seen[index] = 1
        previous = index
    return seen, short, empty


def read(path, first, count, scale):
    checksum = path.with_suffix('.zip.CHECKSUM').read_text().split()
    digest = sha256(path.read_bytes()).hexdigest()
    if checksum != [digest, path.name]:
        raise ValueError('checksum')
    with ZipFile(path) as archive:
        if archive.namelist() != [path.stem + '.csv']:
            raise ValueError('member')
        with archive.open(archive.namelist()[0]) as rows:
            return digest, *inspect_rows(rows, first, count, scale)


def blocked(grid):
    return [i for i in range(0, len(grid)-1, DAY)
            if sum(grid[i:i+DAY+1]) != DAY+1]


def utc(i):
    return (BEGIN + timedelta(minutes=i)).strftime('%Y-%m-%dT%H:%MZ')


def gaps(grid):
    result = []
    pos = 0
    while (start := grid.find(b'\x00', pos)) >= 0:
        pos = grid.find(b'\x01', start)
        if pos < 0:
            pos = len(grid)
        result.append([utc(start), utc(pos-1), pos-start])
    return result


def audit(folder):
    grid = bytearray(MINUTES+1)
    records = {}
    partial, no_trades = [], []
    dates = [BEGIN.replace(year=y, month=m) for y in range(2022, 2027)
             for m in range(1, 13) if (y, m) != (2026, 12)]
    for start in dates + [END - timedelta(days=d) for d in range(31, -1, -1)]:
        daily = start >= END - timedelta(days=31)
        suffix = start.strftime('%Y-%m-%d' if daily else '%Y-%m')
        path = folder / ('BTCUSDT-1m-' + suffix + '.zip')
        count = DAY if daily else calendar.monthrange(start.year, start.month)[1]*DAY
        offset = (start-BEGIN).days*DAY
        try:
            digest, seen, short, empty = read(path, int(start.timestamp()), count,
                                             1000 if start.year < 2025 else 1000000)
        except (OSError, ValueError, BadZipFile, IndexError) as err:
            records[suffix] = {'error': type(err).__name__, 'detail': str(err)}
        else:
            used = 1 if start == END else count
            grid[offset:offset+used] = seen[:used]
            partial.extend(offset+i for i in short if i < used)
            no_trades.extend(offset+i for i in empty if i < used)
            records[suffix] = {'sha256': digest, 'rows': sum(seen)}
    missing = gaps(grid)
    present = sum(grid)
    for i in partial:
        grid[i] = 0
    bad = blocked(grid)
    summary = {}
    for year in range(2022, 2027):
        a = (BEGIN.replace(year=year)-BEGIN).days*DAY
        b = (BEGIN.replace(year=year+1)-BEGIN).days*DAY
        summary[year] = dict(expected=b-a, verified=sum(grid[a:b]),
                             blocked_days=sum(a <= i < b for i in bad))
    # Independent calendar totals, including leap day and the shared exit.
    assert sum(r['expected'] for r in summary.values()) == (365*5+1)*DAY
    assert sum(r['verified'] for r in summary.values()) + grid[-1] == sum(grid)
    return dict(years=summary, final_midnight=bool(grid[-1]),
                required=len(grid), present=present, verified=sum(grid),
                absent_inclusive=missing, irregular_close=[utc(i) for i in partial],
                zero_trade_minutes=len(no_trades),
                zero_trade_dates=sorted({utc(i)[:10] for i in no_trades}),
                blocked_dates=[utc(i)[:10] for i in bad], archives=records)


if __name__ == '__main__':
    print(json.dumps(audit(Path('cache')), indent=2))
