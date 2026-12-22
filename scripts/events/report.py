"""Reproduce the fixed event study from timestamped release windows."""
from prices import HERE, stamp
from calc import run, MARKETS
from pathlib import Path
import csv
import json
from hashlib import sha256


def save(name,rows):
    with open(name+'.csv','w') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        writer.writeheader()
        for row in rows:
            writer.writerow({k:round(v,6) if isinstance(v,float) else v for k,v in row.items()})


def calendar():
    out={}
    for r in csv.DictReader((HERE/'calendar.csv').read_text().splitlines()):
        key=r['day'],r['kind']
        delta=round(float(r['actual'])-float(r['consensus']),4)
        assert delta==float(r['diff']) and key not in out
        assert r['surprise']==('higher' if delta>0 else 'lower' if delta<0 else 'equal')
        out[key]=r
    return out


def load():
    dates=calendar()
    windows={}
    for line in (HERE/'inputs.sha256').read_text().splitlines():
        digest,name=line.split()
        raw=Path(name).read_bytes()
        if sha256(raw).hexdigest()!=digest:
            raise ValueError(name)
        for e in json.loads(raw):
            key=e['day'],e['kind'],e['market']
            assert key not in windows and len(e['bars'])==303
            windows[key]=e
    events=[]
    for key,r in dates.items():
        for m in MARKETS:
            e=windows.pop((*key,m),dict(market=m,bars=[None]*303))
            e.update(r)
            events.append(e)
    assert not windows
    return events


if __name__=='__main__':
    events=load()
    ledger,summary,reactions=run(events)
    save('ledger',ledger)
    save('summary',summary)
    save('reactions',reactions)
    save('primary',[r for r in summary if r['minutes']==15])
    save('surprises',[r for r in reactions if r['minutes']==15 and r['kind']!='ALL' and r['surprise']!='unknown'])
    save('coverage',[dict(market=e['market'],day=e['day'],kind=e['kind'],
                          release_utc=stamp(e),continuous=next((i for i,b in enumerate(e['bars']) if b is None),303),
                          funding_ok=e['market'] not in ('BTC','ETH') or e.get('funding') is not None)
                     for e in events])
    # Descriptive only: a historical calendar does not establish real-time availability.
    groups={}
    for row in ledger:
        if row['minutes']==15 and row['strategy']=='continue':
            k=tuple(row[f] for f in ('market','kind','period','surprise'))
            groups.setdefault(k,[]).append(row)
    from statistics import fmean
    save('conditional',[dict(market=m,kind=k,period=p,surprise=s,n=len(v),
                             net_bp=fmean(r['net_bp'] for r in v),
                             stress_bp=fmean(r['stress_bp'] for r in v))
                        for (m,k,p,s),v in sorted(groups.items())])
