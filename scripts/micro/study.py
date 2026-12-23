"""Reproduce #2280 with minute bars. No daily-price fallback."""
import csv
from datetime import datetime
from pathlib import Path
from statistics import median
from zoneinfo import ZoneInfo
from calc import run

NY = ZoneInfo("America/New_York")
HERE = Path(__file__).parent


def features():
    volumes = []
    with (HERE/'eth.csv').open() as f:
        for row in csv.DictReader(f):
            day = row['day']
            a,b = int(row['start']),int(row['end'])
            volume = float(row['quote'])*3600/(b-a)
            if day >= '2022':
                opened = datetime.fromisoformat(day+'T18:00').replace(tzinfo=NY)
                assert opened.timestamp() == b+900 and len(volumes)>=12
                yield dict(day=day, eth=float(row['spot1'])/float(row['spot0'])-1,
                           high=volume>median(volumes[-12:]),
                           rising=float(row['oi1'])>float(row['oi0'])), b+900
            volumes.append(volume)


def add(series,ts,o,c):
    if ts%60 or ts in series:
        raise ValueError(f'not a unique minute {ts}')
    prices = float(o),float(c)
    if not all(0 < p < 100000 and (4*p).is_integer() for p in prices):
        raise ValueError(prices)
    series[ts] = prices


def stitched():
    markets={'NQ':{},'ES':{}}
    for path in sorted(Path('.').glob('??_1min_*.csv')):
        with path.open() as f:
            for r in csv.DictReader(f):
                t=datetime.fromisoformat(r['datetime'])
                if t.weekday()!=6 or t.hour not in (18,19):
                    continue
                if t.utcoffset()!=t.astimezone(NY).utcoffset() or t.microsecond:
                    raise ValueError(t)
                add(markets[path.name[:2]],t.timestamp(),r['open'],r['close'])
    return markets


def save(name,rows):
    with open(name+'.csv','w') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)




def older_nq():
    import zipfile
    import io
    from hashlib import sha256
    with zipfile.ZipFile('nq.zip') as archive:
        raw = archive.read('Dataset_NQ_1min_2022_2025.csv')
    if sha256(raw).hexdigest()!='1577e60a7feab411e49da7a56c7052a64738cd1757cfd60aa11fd783ff43b60b':
        raise ValueError('NQ history changed')
    series={}
    for r in csv.DictReader(io.StringIO(raw.decode())):
        stamp=r['timestamp ET']
        if ' 18:' not in stamp and ' 19:' not in stamp:
            continue
        t=datetime.strptime(stamp,'%m/%d/%Y %H:%M').replace(tzinfo=NY)
        if t.weekday()==6:
            add(series,t.timestamp()-60,r['open'],r['close'])
    return series


def study(sources):
    ledgers,summaries,coverage,comparison=[],[],[],[]
    for name,markets in sources.items():
        events=[]
        for feature,start in features():
            for market,series in markets.items():
                bars=[series.get(start+60*i) for i in range(92)]
                events.append(dict(**feature,market=market,bars=bars))
                coverage.append(dict(source=name,**feature,market=market,
                                     contiguous=bars.index(None) if None in bars else 92))
                if name!='BARS':
                    ref=sources['BARS'][market]
                    diffs=[v[0]-ref[start+i*60][0] for i,v in enumerate(bars)
                           if v and start+i*60 in ref]
                    if diffs:
                        comparison.append(dict(source=name,market=market,day=feature['day'],
                                               count=len(diffs),offset=diffs[0],
                                               spread=max(diffs)-min(diffs)))
        trades,summary=run(events)
        ledgers.extend(dict(source=name,**r) for r in trades)
        summaries.extend(dict(source=name,**r) for r in summary if r['market'] in markets)
    save('coverage',coverage)
    save('comparison',comparison)
    save('ledger',ledgers)
    save('summary',summaries)


def older_es():
    from hashlib import sha256
    import pyarrow.parquet as pq
    if sha256(Path('es.parquet').read_bytes()).hexdigest()!='60341739833d7fe98bbfd4c598e5885d04509c9133aa295f165f5243274a4e3a':
        raise ValueError('ES history changed')
    wanted={start+60*i for _,start in features() for i in range(92)}
    series,ids={},{}
    for batch in pq.ParquetFile('es.parquet').iter_batches(
            columns=['datetime','instrument_id','open','close']):
        for t,k,o,c in zip(*(column.to_pylist() for column in batch.columns)):
            if t.tzinfo is None:
                raise ValueError('missing zone')
            ts=t.timestamp()
            if ts in wanted:
                day=t.astimezone(NY).date()
                if k is None or ids.setdefault(day,k)!=k:
                    raise ValueError('contract switch')
                add(series,ts,o,c)
    return series




def audit(markets):
    starts={x['day']:s for x,s in features()}
    rows=[]
    with (HERE/'legacy.csv').open() as f:
        for r in csv.DictReader(f):
            t=starts[r['day']]
            series=markets[r['market']]
            if t not in series or t+600 not in series:
                continue
            actual,ten=series[t][0],series[t+600][0]
            hourly,daily=float(r['sun_open']),float(r['mon_open'])
            rows.append(dict(day=r['day'],market=r['market'],minute0=actual,minute10=ten,
                             hourly=hourly,daily=daily,hour_at_zero=hourly==actual,
                             hour_at_ten=hourly==ten,day_at_zero=daily==actual))
    save('audit',rows)


if __name__=='__main__':
    bars=stitched()
    study({'BARS':bars,'TGT':{'NQ':older_nq()},'HF':{'ES':older_es()}})
    audit(bars)
