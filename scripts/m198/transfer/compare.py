"""M19.73. Fixed ranking. Historical, no live outputs."""
from acquire import *
from ledger import settle,save
from collections import defaultdict
from math import isfinite
def entry(s,t):
    path,_=minute(s,t)
    if not path.exists():return None
    data=sorted(json.loads(path.read_text())['data'],key=lambda x:int(x[0]))
    if [int(x[0]) for x in data]!=list(range(t,t+6*M,M)) or any(x[-1]!='1' for x in data):return None
    if not float(data[5][5])>0:return None
    return float(data[5][1])
def rising(s,t):
    oi={}
    for path in set(dict(times(s,t))):
        if not path.exists():return None
        for x in read(path):
            q=int(dt.datetime.fromisoformat(x[0]).replace(tzinfo=dt.timezone.utc).timestamp()*1000)
            guard(q)
            if x[1]!=symbol(s) or q in oi:raise ValueError('OI')
            try:oi[q]=float(x[2])
            except ValueError:continue
    a,b=oi.get(t-5*M),oi.get(t+235*M)
    if not all(v and isfinite(v) and v>0 for v in (a,b)):return None
    return b>a
def duration(b,i,px,up):
    if b[i+15]['close']<=max(px,b[i+13]['close']):return 16
    if up is None:return None
    return 32 if up else 16
def summary(s,panel):
    vol,b,r=panel
    cand=pending(s,b)
    missing=[]
    raw=list(accepted(s,cand,missing))
    rows=[]
    for i in raw:
        t=b[i]['time']
        px=entry(s,t)
        k=duration(b,i,px,rising(s,t)) if px else None
        rows.append((i,px,k))
    return dict(symbol=s,turnover_usdt=round(vol),pre_spot=len(cand),spot_missing=len(missing),signals=len(raw),
                missing_entry=sum(px is None for i,px,k in rows),missing_oi=sum(bool(px) and k is None for i,px,k in rows)),rows
def account(s,b,r,rows,rule,cost):
    cash=1000.
    free=ext=0
    net=[];weekly=defaultdict(float)
    log=[]
    for i,px,k in rows:
        t=b[i]['time']
        start=t+5*M
        if start<free:continue
        j=i+(k if rule=='oi' else 16)
        free=b[j]['time']
        ext+=int(j-i==32)
        qty=min(1000.,cash)/px
        events=[(x['time'],x['open'],r[x['time']]) for x in b[i:j+1] if x['time'] in r]
        gross,fees,funding,v=settle(1,qty,start,free,px,b[j]['open'],events,cost)
        cash+=v
        weekly[dt.datetime.fromtimestamp(start/1000,dt.timezone.utc).isocalendar()[:2]]+=v
        net.append(v)
        log.append(dict(symbol=s,signal=t,rule=rule,bps=cost,entry=px,duration=j-i,net=v))
    def drop(values,n):return round(sum(net)-sum(sorted([x for x in values if x>0],reverse=True)[:n]),6)
    return dict(symbol=s,rule=rule,bps=cost,trades=len(net),extended=ext,net=round(sum(net),6),no3=drop(net,3),no5w=drop(weekly.values(),5)),log
def run(out):
    guard()
    out.mkdir(exist_ok=True,parents=True)
    cov=[];acc=[];logs=[];sources=set()
    for rank,(s,panel) in enumerate(panels().items(),1):
        info,rows=summary(s,panel)
        sources.add(Path('/tmp/bvol')/(symbol(s)+'-15m-2026-10.zip'))
        for i in pending(s,panel[1]):
            path,t=pressure(s,i)
            sources.add(Path('/tmp/bvol')/(symbol(s)+'-15m-'+period(t)+'.zip'))
            if path.exists():sources.add(path)
        for i,_,_ in rows:
            t=panel[1][i]['time']
            sources.add(minute(s,t)[0])
            if panel[1][i+15]['close']>panel[1][i+13]['close']:sources.update(dict(times(s,t)))
        cov.append(dict(rank=rank,**info))
        if any(info[k] for k in ('spot_missing','missing_entry','missing_oi')):continue
        for rule in ('wait','oi'):
            for cost in (7,14):
                a,log=account(s,panel[1],panel[2],rows,rule,cost)
                acc.append(dict(rank=rank,**a));logs.extend(log)
    pins=sorted((p.parent.name,p.name,digest(p)) for p in sources)
    (out/'sources.sha256').write_text(hashlib.sha256(json.dumps(pins).encode()).hexdigest()+'\n')
    save(out/'coverage.csv',cov)
    if acc:save(out/'results.csv',acc)
    agg=[]
    for limit in (30,32):
        for cost in (7,14):
            for rule in ('wait','oi'):
                v=[x for x in acc if x['rule']==rule and x['bps']==cost and x['rank']<=limit]
                if not v:continue
                agg.append(dict(limit=limit,bps=cost,rule=rule,markets=len(v),active=sum(x['trades']>0 for x in v),
                    green=sum(x['net']>0 for x in v),positive_no3=sum(x['no3']>0 for x in v),positive_no5w=sum(x['no5w']>0 for x in v),
                    trades=sum(x['trades'] for x in v),extended=sum(x['extended'] for x in v),
                    mean_net=round(sum(x['net'] for x in v)/len(v),6)))
    save(out/'summary.csv',agg)
    if logs:save(out/'trades.csv',logs)
    for cost in (7,14):
        for rule in ('wait','oi'):
            v=[a for a in acc if a['rule']==rule and a['bps']==cost]
            print(cost,rule,len(v),*(sum(x[key] for x in v) for key in ('trades','extended','net','no3','no5w')),sum(x['net']>0 for x in v))
if __name__=='__main__':run(Path(sys.argv[1]))
