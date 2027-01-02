"""NS02, offline, fixed UTC dates. No parameter search."""
import csv
import hashlib
import json
import sys
from datetime import date, timedelta
from decimal import Decimal as D
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).parent
DAY = timedelta(days=1)
START = date(1970,1,1)


def calendar():
    for y in range(2022,2027):
        for m in range(1,13):
            first = date(y,m,1)
            if first == date(2022,1,1):
                continue
            for arm,offset in [('turn',-1),('control',13)]:
                t = first + offset*DAY
                yield first.isoformat()[:7],arm,t,t+4*DAY


def minutes(start,end):
    return range((start-START).days*1440,(end-START).days*1440+1)


def read_prices(cache):
    pins = json.loads((ROOT/'sources.json').read_text())
    target = set()
    for _,_,start,end in calendar():
        slot = minutes(start,end)
        if not target.isdisjoint(slot):
            raise ValueError('overlap')
        target.update(slot)
    opens = {}
    last = -1
    for key,pin in sorted(pins.items()):
        path = cache/f'BTCUSDT-1m-{key}.zip'
        if hashlib.sha256(path.read_bytes()).hexdigest()!=pin:
            raise ValueError('checksum '+key)
        size = 60000000 if key>='2025' else 60000
        with ZipFile(path) as z, z.open(path.stem+'.csv') as fp:
            for line in fp:
                fields = line.split(b',')
                i,rest = divmod(int(fields[0]),size)
                if i<=last or rest:
                    raise ValueError('out of order or duplicate')
                last = i
                if i not in target:
                    continue
                if len(fields)!=12 or int(fields[6])!=(i+1)*size-1 or int(fields[8])<=0:
                    raise ValueError('incomplete or no trade')
                value = D(fields[1].decode())
                if not value.is_finite() or value<=0:
                    raise ValueError('price')
                opens[i] = value
    if opens.keys()!=target:
        raise ValueError('missing minute')
    return opens


def net(x,y,bp):
    qty = D(1000)/x
    return qty*(y-x)-qty*(x+y)*D(bp)/10000


def evaluate(prices):
    for month,arm,start,end in calendar():
        idx = minutes(start,end)
        x,y = prices[idx[0]],prices[idx[-1]]
        for bp in (11,33):
            yield dict(month=month,arm=arm,bp=bp,start=start,end=end,
                       opening=x,closing=y,net=net(x,y,bp))


def summary(values):
    equity = peak = D(1000)
    dd = D(0)
    for v in values:
        equity += v
        peak = max(peak,equity)
        dd = max(dd,peak-equity)
    return dict(n=len(values),wins=sum(v>0 for v in values),
                net=sum(values),ex3=sum(sorted(values)[:-3]),closed_dd=dd)


def report(rows):
    results = {}
    for year in ['development','known_2026']:
        block = results[year] = {}
        for bp in (11,33):
            pair = {}
            for arm in ('turn','control'):
                values = [r['net'] for r in rows if r['bp']==bp and r['arm']==arm
                          and r['month'].startswith('2026')==(year=='known_2026')]
                if len(values)!=(12 if year=='known_2026' else 47):
                    raise ValueError('incomplete sample')
                pair[arm] = summary(values)
            pair['advantage'] = pair['turn']['net']-pair['control']['net']
            block[str(bp)] = pair
        stress = block['33']
        block['pass'] = min(stress['advantage'],stress['turn']['net'],stress['turn']['ex3'])>0
    results['decision'] = 'further validation' if all(b['pass'] for b in results.values()) else 'reject'
    return results


def validate(rows,ref):
    def index(records):
        result = {}
        for row in records:
            key = row['month'],row['arm'],int(row['bp'])
            if key in result:
                raise ValueError('duplicate')
            result[key] = D(row['net'])
        return result
    a,b = index(rows),index(ref)
    if a.keys()!=b.keys() or len(a)!=236 or any(abs(v-b[k])>D('1e-8') for k,v in a.items()):
        raise ValueError('reference mismatch')


if __name__=='__main__':
    rows = list(evaluate(read_prices(Path(sys.argv[1]))))
    with open(sys.argv[2]) as f:
        validate(rows,csv.DictReader(f))
    with open('trades.csv','w',newline='') as f:
        out = csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        out.writeheader()
        out.writerows(rows)
    print(json.dumps(report(rows),default=lambda v:float(round(v,6)),indent=2))
