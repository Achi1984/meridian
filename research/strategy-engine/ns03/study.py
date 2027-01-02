"""NS03 #3976. Fixed BTCUSDT spot diagnostic. Run from this directory."""
import csv
import hashlib
import json
import sys
from datetime import date, timedelta
from decimal import Decimal as D
from pathlib import Path
from zipfile import ZipFile

START = date(2024, 1, 1)
END = date(2027, 1, 1)
FIRST = (START - date(1970, 1, 1)).days * 86400
CASES = ('base', 'triple', 'adverse')
ARMS = ('NS03', 'control')


def require(ok, label):
    if not ok:
        raise ValueError(label)


def parse(line, second, scale):
    f = line.rstrip().split(b',')
    require(len(f) == 12 and int(f[0]) == second * scale and
            int(f[6]) == (second + 60) * scale - 1, 'minute')
    o,h,l,c,v,q,b,bq = [D(f[i].decode()) for i in (1,2,3,4,5,7,9,10)]
    require(all(x.is_finite() for x in (o,h,l,c,v,q,b,bq)) and
            0 < l <= min(o,c) <= max(o,c) <= h, 'OHLC')
    require(0 <= b <= v and v > 0 and 0 <= bq <= q and q > 0 and
            int(f[8]) > 0, 'volume')
    return o,h,l,c,2*b-v


def bars(cache):
    pins = json.loads(Path('sources.json').read_text())
    require(len(pins)==66, 'manifest')
    t = FIRST
    for key, pin in sorted(pins.items()):
        path = cache / f'BTCUSDT-1m-{key}.zip'
        require(hashlib.sha256(path.read_bytes()).hexdigest()==pin, key)
        scale = 1000 if key.startswith('2024') else 1000000
        with ZipFile(path) as z, z.open(path.stem+'.csv') as f:
            for line in f:
                yield parse(line, t, scale)
                t += 60


def net(entry, exit_price, bp):
    fee = D(bp)/10000
    return 1000 * ((exit_price/entry)*(1-fee) - (1+fee))


def decision(day):
    delta = sum(row[4] for row in day[:720])
    arm = 'cash'
    if day[719][3] > day[0][0] and delta:
        arm = 'NS03' if delta < 0 else 'control'
    return arm, delta


def stats(values):
    require(len(values)>=30, 'sample')
    peak = bal = dd = D(0)
    for value in values:
        bal += value
        peak = max(peak, bal)
        dd = max(dd, peak-bal)
    return dict(n=len(values), net=bal, mean=bal/len(values),
                dd=dd, ex3=sum(sorted(values)[:-3]))


def veto(a,b):
    return [k for k,fail in [('cash',a['net']<=0),('control',a['mean']<=b['mean']),
                              ('ex3',a['ex3']<=0),('dd',a['dd']>200)] if fail]


def run(cache, reference):
    rows = {}
    check = {}
    with open(reference) as f:
        ref = iter(list(csv.reader(f)))
    stream = bars(cache)
    for j in range((END-START).days):
        d = START + timedelta(days=j)
        day = [next(stream) for _ in range(1440)]
        arm, delta = decision(day)
        r = next(ref)
        require(r[:2]==[d.isoformat(),arm] and D(r[2])==delta*10**8, str(d))
        if arm=='cash':
            require(len(r)==3, 'cash')
            continue
        entry, exit_ = day[721], day[1439]
        values = (net(entry[0],exit_[0],11), net(entry[0],exit_[0],33),
                  net(entry[1],exit_[2],11))
        require(len(r)==6 and all(abs(x-D(y))<D('1e-8')
                for x,y in zip(values,r[3:])), 'pnl '+str(d))
        rows[d] = (arm,delta,entry[0],exit_[0],entry[1],exit_[2],*values)
        check[d] = [float(x) for x in r[3:]]
    require(next(stream,None) is None and next(ref,None) is None, 'tail')
    report = {}
    for year in (False,True):
        group = report['2026' if year else '2024-25'] = {}
        for i,case in enumerate(CASES):
            s = group[case] = {}
            for arm in ARMS:
                keys = [d for d in rows if (d.year==2026)==year and rows[d][0]==arm]
                a = stats([rows[d][6+i] for d in keys])
                independent_check([check[d][i] for d in keys], a)
                s[arm] = a
            s['veto'] = veto(s['NS03'],s['control'])
    with open('trades.csv','w') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['date','arm','delta_btc','open_in','open_out','high_in','low_out',*CASES])
        for d,row in rows.items():
            w.writerow([d,*row[:6],*[f'{x:.10f}' for x in row[6:]]])
    return report


def independent_check(values, actual):
    from itertools import accumulate
    from math import fsum
    balances = list(accumulate(values, initial=0.0))
    dd = max(x-min(balances[i:]) for i,x in enumerate(balances))
    for key, expected in [('dd',dd), ('net',fsum(values)),
                          ('mean',fsum(values)/len(values)),
                          ('ex3',fsum(values)-fsum(sorted(values,reverse=True)[:3]))]:
        require(abs(float(actual[key])-expected)<1e-7, 'reference '+key)


if __name__ == '__main__':
    print(json.dumps(run(Path(sys.argv[1]),sys.argv[2]),indent=2,default=lambda v:f'{v:.8f}'))
