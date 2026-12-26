"""MQ11-13. Fixed historical replay #2602. Input: OKX zip, Binance JSON."""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from pathlib import Path
import csv, json, hashlib, zipfile, sys, math
from statistics import median
import numpy as np

HERE=Path(__file__).parent
STEP=900000
DAY=96
START=1792627200000
END=1796083200000
LOCK=int(datetime(2027,1,1,tzinfo=ZoneInfo('Europe/Vienna')).timestamp()*1000)
OKX='5dba9b5517ea388bb595a3708ed431cf150dafe72906ee36badc9065f68dcebe'
BIN='fdb7f746f21e7f0fea9770a8f28098bc38167004f0aaedd0f4f5c9ed68049318'
FEATURES=['trend1','trend7','vol','funding_positive']

def guard():
    if datetime.now(ZoneInfo('Europe/Vienna')).year>=2027:
        raise ValueError('locked')

def stamp(t):
    return datetime.fromtimestamp(t/1000,timezone.utc).isoformat()

def read(path,digest):
    guard()
    if hashlib.sha256(Path(path).read_bytes()).hexdigest()!=digest:
        raise ValueError('input changed')
    if digest==OKX:
        with zipfile.ZipFile(path) as z:
            data=json.loads(z.read('alt-results/ALGO.json'))
    else:
        data=json.loads(Path(path).read_text())
    b=data['bars']
    r={int(k):v for k,v in data['rates'].items()}
    a,z=b[0]['time'],b[-1]['time']+STEP
    if not 0<a<z<=LOCK or [x['time'] for x in b]!=list(range(a,z,STEP)) or set(r)!=set(range(a,z,32*STEP)):
        raise ValueError('timeline')
    for x in b:
        if not (0<x['low']<=min(x['open'],x['close'])<=max(x['open'],x['close'])<=x['high'] and x['volume']>=0):
            raise ValueError('invalid bar')
    if not all(map(math.isfinite,r.values())):
        raise ValueError('rates')
    return b,r

def signals(b):
    ans=[]
    for i in range(100,len(b)):
        p=b[i-1]
        if (p['high']>=1.02*b[i-4]['open'] and p['close']<p['open'] and
            p['close']<=.995*p['high'] and p['volume']>=1.5*median(q['volume'] for q in b[i-97:i-1])):
            ans.append(i)
    return ans

def features(b,r,i):
    # Only closes through i-1. Compare last day to seven earlier disjoint days.
    last=b[i-1]['close']
    t=b[i]['time']
    latest=max((k for k in r if k<t),default=None)
    def rv(k):
        return sum(math.log(b[j]['close']/b[j-1]['close'])**2 for j in range(k-DAY,k))
    return dict(trend1=int(last>b[i-1-DAY]['close']),
                trend7=int(last>b[i-1-7*DAY]['close']) if i>7*DAY else None,
                vol=int(rv(i)>sum(rv(i-DAY*j) for j in range(1,8))/7) if i>8*DAY else None,
                funding_positive=int(r[latest]>0) if latest is not None else None)

def simulate(b,r,sig,factor,flat_fee=False):
    cash=peak=1000.
    free=draw=pending=0
    trades=[]
    episode=0
    prior=-DAY
    for i in sig:
        if i-prior>=DAY:
            episode+=1
        prior=i
        if i<free or cash<=0:
            continue
        j=i+16
        if j>=len(b):
            pending=1
            break
        free=j
        entry=b[i]['open']
        qty=min(1000.,cash)/entry
        fee=qty*entry*.0007*factor
        paid=0
        for k in range(i,j+1):
            price=b[k]['open']
            if k>i:
                paid+=qty*price*r.get(b[k]['time'],0)
            gross=qty*(price-entry)
            net=gross-paid-fee-(qty*(entry if flat_fee else price)*.0007*factor if k==j else 0)
            peak=max(peak,cash+net)
            draw=max(draw,1-(cash+net)/peak)
        cash+=net
        trades.append(dict(i=i,at=b[i]['time'],entry=stamp(b[i]['time']),end=b[j]['time'],
                           episode=episode,gross=gross,fee=fee+qty*(entry if flat_fee else price)*.0007*factor,
                           funding=paid,net=net,**features(b,r,i)))
    return trades,draw,pending

def summary(ts,dd,pending):
    ep={}
    for t in ts:
        ep[t['episode']]=ep.get(t['episode'],0)+t['net']
    pos=sorted([t['net'] for t in ts if t['net']>0],reverse=True)
    total=sum(ep.values())
    return dict(n=len(ts),wins=len(pos),episodes=len(ep),pending=pending,
                gross=sum(t['gross'] for t in ts),fees=sum(t['fee'] for t in ts),
                funding=sum(t['funding'] for t in ts),net=total,dd_pct=100*dd,
                no3=total-sum(pos[:3]),no_episode=total-max([0,*ep.values()]))

def test(ts,key,start,end):
    n=math.ceil((end-start)/STEP/DAY/7)
    a=np.zeros((n,4))
    for t in ts:
        if t[key] is not None:
            v=t[key]
            j=(t['at']-start)//(STEP*DAY*7)
            a[j,v]+=1
            a[j,v+2]+=t['net']
    c0,c1,z0,z1=a.sum(axis=0)
    out=dict(n0=int(c0),n1=int(c1),mean0=z0/c0 if c0 else None,mean1=z1/c1 if c1 else None,
             weeks0=int(np.count_nonzero(a[:,0])),weeks1=int(np.count_nonzero(a[:,1])),p=1.,tested=False)
    if min(out['weeks0'],out['weeks1'])<10:
        return out
    # Centred circular four-week block bootstrap, recompute both denominators.
    rng=np.random.default_rng(2602)
    diff=z1/c1-z0/c0
    hits=valid=0
    for _ in range(50):
        blocks=rng.integers(n,size=(1000,math.ceil(n/4),1))
        idx=((blocks+np.arange(4))%n).reshape(1000,-1)[:,:n]
        x,y,u,v=a[idx].sum(axis=1).T
        ok=(x>0)&(y>0)
        valid+=int(ok.sum())
        hits+=int((np.abs(v[ok]/y[ok]-u[ok]/x[ok]-diff)>=abs(diff)).sum())
    if valid>=49000:
        out.update(p=(1+hits)/(1+valid),tested=True)
    return out

def save(name,rows):
    with (HERE/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

def run(ok,binance,check=False):
    data={'OKX':read(ok,OKX),'Binance':read(binance,BIN)}
    audit=[]
    results=[]; journal=[]; tests=[]; raw=[]; matched=0
    for period,venues in [('common',list(data)),('prior',['Binance']),('octnov',list(data)),('dec',list(data)),('year',['Binance'])]:
        panel={}
        for venue in venues:
            bars,rates=data[venue]
            a,z={'common':(START,1797811200000),'prior':(0,START),'octnov':(START,END),'dec':(END-100*STEP,1797811200000),'year':(1764547200000-100*STEP,END)}[period]
            b=[q for q in bars if a<=q['time']<z]
            r={k:v for k,v in rates.items() if a<=k<z}
            panel[venue]=(b,r,signals(b))
        if len(venues)==2:
            left,right=panel.values()
            if [x['time'] for x in left[0]]!=[x['time'] for x in right[0]]:
                raise ValueError('unpaired')
            panel['shared']=(None,None,sorted(set(left[2])&set(right[2])))
            for i in sorted(set(left[2])|set(right[2])):
                raw.append(dict(period=period,time=stamp(left[0][i]['time']),OKX=int(i in left[2]),Binance=int(i in right[2])))
        for venue in venues:
            b,r,own=panel[venue]
            for source in (panel if len(venues)==2 else [venue]):
                for factor in [1,2]:
                    sig=panel[source][2]
                    ts,dd,pending=simulate(b,r,sig,factor)
                    meta=dict(period=period,execution=venue,signal=source,cost=factor)
                    results.append(dict(**meta,first=stamp(b[100]['time']),last=stamp(b[-1]['time']),signals=len(sig),**summary(ts,dd,pending)))
                    journal.extend(dict(**meta,**t) for t in ts)
                    if source!=venue:
                        continue
                    if check:
                        import reference
                        ref=reference.simulate(b,r,factor)
                        flat=simulate(b,r,sig,factor,True)[0]
                        if (len(ref)!=len(ts) or len(flat)!=len(ref) or [i for i in range(100,len(b)) if reference.signal(b,i)]!=own
                            or any(t['at']!=u or t['end']!=v or abs(t['net']-p)>1e-7 for t,(u,v,p) in zip(flat,ref))):
                            raise ValueError('independent replication')
                        if [(t['at'],t['end']) for t in flat]!=[(t['at'],t['end']) for t in ts]:
                            raise ValueError('booking mismatch')
                        audit.append(dict(**meta,count=len(ref),reference=sum(x[2] for x in ref),
                                          original=sum(t['net'] for t in ts),
                                          max_abs_flat_delta=max(abs(t['net']-x[2]) for t,x in zip(flat,ref))))
                        matched+=len(ref)
                    for key in FEATURES:
                        tests.append(dict(**meta,feature=key,**test(ts,key,b[100]['time'],b[-1]['time']+STEP)))
    hi=0
    for j,t in enumerate(sorted(tests,key=lambda x:x['p'])):
        hi=max(hi,min(1,t['p']*(len(tests)-j)))
        t['holm']=hi
    if audit:
        save('reference.csv',audit)
    save('results.csv',results)
    save('trades.csv',journal)
    save('features.csv',tests)
    save('signals.csv',raw)
    print('reference bookings',matched,'tests eligible',sum(t['tested'] for t in tests))
if __name__=='__main__':
    run(sys.argv[1],sys.argv[2],'--check' in sys.argv)
