"""M19.132. Read-only ALGOUSDT OI and short-liquidation observations."""
import csv
from datetime import datetime, timezone
import gzip
from hashlib import sha256
import io
import math
from pathlib import Path
import zipfile

from history import guard, M


def day(ts):
    guard(ts)
    if type(ts) is not int or ts < 0:
        raise ValueError('invalid timestamp')
    return datetime.fromtimestamp(ts//1000,timezone.utc).date().isoformat()


def amounts(folder, dates):
    out = {}
    seen = set()
    for d in sorted(dates):
        guard()
        path = folder / f'metrics-{d}.zip'
        checksum = path.with_suffix('.sha256')
        if not path.exists() or not checksum.exists():
            continue
        data = path.read_bytes()
        if checksum.read_text().split()[:1] != [sha256(data).hexdigest()]:
            raise ValueError(f'Binance checksum {d}')
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            name, = archive.namelist()
            for row in csv.DictReader(io.StringIO(archive.read(name).decode('utf-8-sig'))):
                dt = datetime.fromisoformat(row['create_time'])
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                ts = int(dt.timestamp()*1000)
                if dt.microsecond or row['symbol']!='ALGOUSDT' or day(ts)!=d or ts in seen:
                    raise ValueError('invalid or duplicate OI observation')
                seen.add(ts)
                try:
                    value = float(row['sum_open_interest'])
                except (TypeError,ValueError):
                    continue
                if 0 < value < math.inf:
                    out[ts] = value
    return out


def liquidations(folder, dates):
    samples = folder / 'verify' / 'samples.csv'
    pins = {}
    if samples.exists():
        with samples.open(encoding='utf-8-sig') as source:
            for row in csv.DictReader(source):
                if row['date'] in pins:
                    raise ValueError('duplicate sample manifest date')
                pins[row['date']] = row['sha256']
    by_day = {}
    for d in sorted(dates):
        guard()
        path = folder / f'{d}.csv.gz'
        if not path.exists():
            continue
        data = path.read_bytes()
        if d in pins and pins[d]!=sha256(data).hexdigest():
            raise ValueError(f'liquidation checksum {d}')
        seen, buys = set(), []
        for row in csv.DictReader(io.StringIO(gzip.decompress(data).decode('utf-8-sig'))):
            ts, receipt = int(row['timestamp']), int(row['local_timestamp'])
            guard(ts//1000)
            guard(receipt//1000)
            key = tuple(row.values())
            if (row['symbol']!='ALGOUSDT' or row['exchange']!='binance-futures'
                    or row['side'] not in ('buy','sell') or key in seen
                    or min(ts,receipt)<0 or day(receipt//1000)!=d):
                raise ValueError('invalid liquidation record')
            seen.add(key)
            if row['side']=='buy':
                buys.append((ts,receipt))
        if seen:
            by_day[d] = buys
    return by_day


def window(ts):
    guard(ts)
    return {day(ts-60*M),day(ts-1)}


def count(buys,ts):
    dates = window(ts)
    if not dates.issubset(buys):
        return None
    return sum((ts-60*M)*1000<=event<ts*1000 and receipt<ts*1000
               for d in dates for event,receipt in buys[d])


def observations(times,root=Path('/tmp')):
    guard()
    times = list(times)
    if len(set(times))!=len(times):
        raise ValueError('duplicate signal')
    for ts in times:
        day(ts)
        if ts%(15*M):
            raise ValueError('quarter-hour grid')
    folder = Path(root)/'m194ctx'
    oi = amounts(folder,{day(t-k*M) for t in times for k in (65,5)})
    buys = liquidations(folder,{d for t in times for d in window(t)})
    return {t:(oi.get(t-65*M),oi.get(t-5*M),count(buys,t)) for t in times}


if __name__=='__main__':
    from filters125 import cases
    from switch130 import BEGIN
    result = observations(t for t in cases() if t>=BEGIN)
    print('signals',len(result),'OI pairs',sum(a is not None and b is not None
          for a,b,_ in result.values()),'buy counts',
          [(day(t),c) for t,(_,_,c) in result.items() if c is not None])
