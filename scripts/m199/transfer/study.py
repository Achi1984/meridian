"""M19.86 – fixed five-market comparison; offline only."""
from inputs import SYMBOLS, panel, required, guard, digest, src
from compare import entry, rising, duration, account, save
from pathlib import Path
from datetime import datetime, timezone
from collections import defaultdict
import sys, json, hashlib

M=60000
def utc(t):
    guard(t)
    return datetime.fromtimestamp(t/1000,timezone.utc)

def inputs(s,b,ii):
    rows=[]
    for i in ii:
        t=b[i]['time']
        px=entry(s,t)
        up=rising(s,t)
        if not px or duration(b,i,px,up) is None or not (b[i]['low']<=px<=b[i]['high']):
            raise ValueError(('missing input',s,t,px,up))
        raw=json.loads(src.minute(s,t)[0].read_bytes())
        if raw['code']!='0':raise ValueError('bad source')
        if any(float(x[5])>0 and not (b[i]['low']<=float(x[3])<=min(float(x[1]),float(x[4]))
                         <=max(float(x[1]),float(x[4]))<=float(x[2])<=b[i]['high']) for x in raw['data']):
            raise ValueError(('inconsistent 1m data',s,t))
        rows.append((i,px,duration(b,i,px,up)))
    return rows

def metrics(trades):
    weeks=defaultdict(float)
    net=[]
    for tr in trades:
        net.append(tr['net'])
        weeks[utc(tr['signal']+5*M).isocalendar()[:2]]+=tr['net']
    def ex(x,k):return round(sum(net)-sum(sorted([v for v in x if v>0],reverse=True)[:k]),6)
    return dict(trades=len(net),extended=sum(a['duration']==32 for a in trades),wins=sum(v>0 for v in net),
                net=round(sum(net),6),no3=ex(net,3),no5w=ex(weeks.values(),5))

def audit(b,r,rows,key,bps,trades):
    cash=peak=1000.
    dd=free=cursor=0
    for i,px,k in rows:
        t=b[i]['time']
        if t+5*M<free:continue
        j=i+(16 if key=='wait' else k)
        free=b[j]['time']
        guard(t,free)
        if cash<=0:raise ValueError('insolvent')
        capital=min(cash,1000.)
        qty=capital/px
        entry_fee=capital*bps/1e4
        fees=entry_fee+qty*b[j]['open']*bps/1e4
        funding=0.
        dd=max(dd,1-(cash-entry_fee)/peak)
        for q in range(i+1,j+1):
            x=b[q]
            funding-=qty*x['open']*r.get(x['time'],0.)
            pnl=qty*(x['open']-px)+funding-(fees if q==j else entry_fee)
            peak=max(peak,cash+pnl)
            dd=max(dd,1-(cash+pnl)/peak)
        tr=trades[cursor]
        if tr['signal']!=t or abs(pnl-tr['net'])>1e-8:raise ValueError('account mismatch')
        cash+=pnl
        cursor+=1
    if cursor!=len(trades):raise ValueError('count mismatch')
    return round(dd*100,6)

def run(out):
    guard()
    annual=[]; results=[]; logs=[]; sources=[]
    for s in SYMBOLS:
        b,r,ii=panel(s)
        jobs=dict(required(s,b,ii))
        for p in jobs:
            h=digest(p)
            if p.suffix=='.zip' and p.with_suffix('.sha256').read_text().split()[0]!=h:
                raise ValueError(p)
            sources.append((p.name,h))
        rows=inputs(s,b,ii)
        for rule in ('wait','oi'):
            for bps in (7,14):
                summary,trades=account(s,b,r,rows,rule,bps)
                stats=metrics(trades)
                if any(v!=stats[k] for k,v in summary.items() if k in stats):raise ValueError('metrics')
                dd=audit(b,r,rows,rule,bps,trades)
                info=dict(symbol=s,rule=rule,bps=bps)
                results.append(dict(**info,signals=len(rows),dd=dd,**stats))
                logs+=trades
                for year in (2024,2025,2026):
                    part=[x for x in trades if utc(x['signal']+5*M).year==year]
                    annual.append(dict(**info,year=year,**metrics(part)))
    h=hashlib.sha256(json.dumps(sorted(sources)).encode()).hexdigest()
    pin=Path(__file__).with_name('sources.sha256')
    if pin.exists() and h!=pin.read_text().strip():raise ValueError('input drift')
    guard()
    out.mkdir(exist_ok=True,parents=True)
    (out/'sources.sha256').write_text(h+'\n')
    save(out/'accounts.csv',results)
    save(out/'annual.csv',annual)
    save(out/'trades.csv',logs)
    print(len(results),len(annual),len(logs),len(sources))

if __name__=='__main__':run(Path(sys.argv[1]))
