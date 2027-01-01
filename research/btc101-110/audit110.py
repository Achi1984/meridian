"""BTC101–110. The 72h outcome is never used to assign a group."""
import csv
from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal
import gzip
from hashlib import sha256
from pathlib import Path


def table(path):
    with open(path) as f:
        return list(csv.DictReader(f))


def write(path,rows):
    with open(path,'w') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def classify(e,o):
    if any(e[k]!=o[k] for k in ('date','reason','side','failed72')):
        raise ValueError('inconsistent observation')
    s=int(e['side'])
    price,bound,a,b=map(Decimal,[e['btc15'],e['threshold'],o['oi05'],o['oi15']])
    if s not in (-1,1) or not all(v.is_finite() and v>0 for v in (price,bound,a,b)):
        raise ValueError('invalid measurement')
    back=int(s*(price-bound)<=0)
    if int(e['outside'])!=1-back or int(o['rising'])!=int(b>a) or e['failed72'] not in ('0','1'):
        raise ValueError('inconsistent flags')
    return dict(date=e['date'],side=s,back15=back,down=int(b<a),oi_delta=str(b-a),
                failed72=int(e['failed72']),reason=e['reason'])


def events():
    a=table('../btc81-90/events90.csv')
    b=table('../btc91-100/signals.csv')
    if len(a)!=len(b) or len({r['date'] for r in a})!=len(a):
        raise ValueError('calendar')
    return [classify(e,o) for e,o in zip(a,b)]


def peak(times):
    t=sorted(set(times))
    start=best=0
    for end,v in enumerate(t):
        while v-t[start]>=60:
            start+=1
        best=max(best,end-start+1)
    return best


def seconds(rows,day):
    lo=int(datetime.fromisoformat(day).replace(tzinfo=timezone.utc).timestamp())*1000000
    hi=lo+900000000
    times={'buy':[],'sell':[]}
    for r in rows:
        t,seen=int(r['timestamp']),int(r['local_timestamp'])
        if lo<=t<hi and lo<=seen<hi:
            if r['symbol']!='BTCUSDT' or r['exchange']!='binance-futures' or r['side'] not in times:
                raise ValueError(day)
            times[r['side']].append(t//1000000)
    return times


def windows():
    pins=Path('pins.txt').read_text().splitlines()
    if len(pins)!=35 or len(set(p.split()[1] for p in pins))!=35:
        raise ValueError('incomplete manifest')
    for line in pins:
        digest,name=line.split()
        if sha256(Path(name).read_bytes()).hexdigest()!=digest:
            raise ValueError(name)
        day=Path(name).stem
        with gzip.open(name,'rt') as f:
            yield day,seconds(csv.DictReader(f),day)


def main():
    data=events()
    write('labels.csv',data)
    stats=[]
    for year in ('2024','2025','2026'):
        for back in (0,1):
            for down in (0,1):
                group=[r for r in data if r['date'].startswith(year) and
                       r['back15']==back and r['down']==down]
                obs=[r for r in group if r['reason']=='observed']
                stats.append(dict(year=year,back15=back,down=down,signals=len(group),
                                  usable=len(obs),failed=sum(r['failed72'] for r in obs),
                                  failures_all=sum(r['failed72'] for r in group)))
    write('groups.csv',stats)
    by={r['date']:r for r in data}
    bursts=[]
    for day,t in windows():
        row=by.get(day,{})
        p,q=peak(t['buy']),peak(t['sell'])
        bursts.append(dict(date=day,signal=int(bool(row)),down=row.get('down'),
                           failed72=row.get('failed72'),buy=len(t['buy']),sell=len(t['sell']),
                           peak_buy=p,peak_sell=q,cluster=int(max(p,q)>=3) if p+q else None))
    write('clusters.csv',bursts)


if __name__=='__main__':
    main()
