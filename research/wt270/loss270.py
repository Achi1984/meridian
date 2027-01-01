"""WT251–260. Frozen WT240 trajectories up to and including the first contact."""
import csv
from datetime import datetime, timezone
from decimal import Decimal
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'wt150'))
from prints import _read

DAY, BAR = 86400000, 900000
# WT240 inputs.json OHLC opens. Index zero is 2026-11-30 00:00 UTC.
OPENS = {623:60.21, 628:61.45, 632:60.69, 638:61.82, 669:61.03,
         681:61.52, 735:61.62, 742:60.10, 747:60.34, 749:59.54, 821:59.92}
LEDGER = '631cc37630452043c34f5240921495761f552e63caacd124ff5d0eb9d8752add'


def ms(s):
    return int(datetime.fromisoformat(s).timestamp()*1000)


def fixture():
    path = ROOT/'wt240/trades.csv'
    if sha256(path.read_bytes()).hexdigest() != LEDGER:
        raise ValueError('WT240 trades changed')
    inputs = ROOT/'wt240/inputs.json'
    if inputs.exists():
        bars = json.loads(inputs.read_text())['bars']
        if any(bars[i][0] != p for i,p in OPENS.items()):
            raise ValueError('WT240 open mismatch')
    origin = ms('2026-11-30T00:00:00+00:00')
    with path.open() as f:
        for x in csv.DictReader(f):
            t = ms(x['entry_utc'])
            yield dict(t=t, exit=ms(x['exit_bar_utc']), d=int(x['direction']),
                       p=OPENS[(t-origin)//BAR], model=x['status'])


def ticks(days, sources):
    for day in days:
        date = datetime.fromtimestamp(day*86400, timezone.utc).date()
        url = f'https://data.binance.vision/data/futures/um/daily/trades/SOLUSDT/SOLUSDT-trades-{date}.zip'
        checksum = _read(url+'.CHECKSUM').decode().split()[0].lower()
        body = _read(url)
        if sha256(body).hexdigest() != checksum:
            raise ValueError('SHA-256 mismatch '+url)
        sources[url] = checksum
        print(date, checksum, flush=True)
        with ZipFile(BytesIO(body)) as z:
            member, = z.infolist()
            if member.file_size > 2500000000 or not member.filename.endswith('.csv'):
                raise ValueError('unexpected member')
            with z.open(member) as f:
                last = last_id = -1
                for n,line in enumerate(f):
                    if not n and line.lower().startswith(b'id,'):
                        continue
                    fields = line.split(b',',5)
                    uid, ts = int(fields[0]), int(fields[4])
                    if ts >= 10**15:
                        ts //= 1000
                    if ts//DAY != day or ts < last or uid <= last_id:
                        raise ValueError('invalid sequence '+url)
                    last, last_id = ts, uid
                    price = float(fields[1])
                    if not (0 < price < float('inf') and 0 < float(fields[2]) < float('inf')):
                        raise ValueError('invalid value '+url)
                    yield ts, price
        del body


def measure(row, tape):
    """Consumes tape through the first touched threshold. No post-exit ticks."""
    p,d,t = row['p'],row['d'],row['t']
    stop = float(Decimal(str(p))*(1-d*Decimal('.015')))
    target = float(Decimal(str(p))*(1+d*Decimal('.025')))
    best = worst = 0.
    first = None
    count = 0
    best_point = worst_point = None
    last_bar = t-BAR
    for ts,price in tape:
        if ts < t:
            continue
        bar = ts//BAR*BAR
        if bar > row['exit'] or bar > last_bar+BAR:
            raise ValueError('missing occupied bar or contact')
        last_bar = bar
        if not count and price != p:
            raise ValueError(('entry open',t,price,p))
        count += 1
        move = d*(price-p)/p
        if first is None and move>0:
            first = ts
        before = best,worst
        if move > best:
            best, best_point = move,(count,price,ts)
        if -move > worst:
            worst, worst_point = -move,(count,price,ts)
        if d*(price-stop)<=0:
            status = 'sl'
        elif d*(price-target)>=0:
            status = 'tp'
        else:
            continue
        points = sorted({x for x in [best_point,worst_point,(count,price,ts)] if x})
        return dict(row, status=status, hit_ms=ts, hit_price=price, first_positive_ms=first,
                    mfe=best, mae=worst, count=count, before_mfe=before[0], before_mae=before[1],
                    prices=[x[1] for x in points], extrema_ms=[x[2] for x in points],
                    match=(bar==row['exit'] and status==row['model']))
    raise ValueError('no contact')


def main():
    rows = list(fixture())
    sources = {}
    tape = ticks(range(rows[0]['t']//DAY,rows[-1]['exit']//DAY+1),sources)
    out = [measure(x,tape) for x in rows]
    for _ in tape:  # finish CRC validation
        pass
    Path('loss.json').write_text(json.dumps(dict(sources=sources,trades=out),indent=2)+'\n')
    print('agreements',sum(x['match'] for x in out),'of',len(out))


if __name__=='__main__':
    main()
