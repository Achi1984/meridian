"""MQ15. Rebalance prospective budgets, never active trades."""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from pathlib import Path
import csv, json, zipfile, hashlib, sys
import numpy as np

HERE = Path(__file__).resolve().parent
DIGEST = '5dba9b5517ea388bb595a3708ed431cf150dafe72906ee36badc9065f68dcebe'
STEP = 900_000
T0 = 1792627200000
END = 60*96
WEEK = 7*96
BEGIN = END - 6*WEEK
HOLD = 16
BUDGET = 1000.
ZONE = ZoneInfo('Europe/Vienna')
LIMIT = int(datetime(2027,1,1,tzinfo=ZONE).timestamp()*1000)

def guard():
    if datetime.now(ZONE).year >= 2027 or T0+END*STEP >= LIMIT:
        raise ValueError('locked')

def stamp(i):
    return datetime.fromtimestamp((T0+i*STEP)/1000,timezone.utc).date().isoformat()

def read(path):
    guard()
    if hashlib.sha256(Path(path).read_bytes()).hexdigest()!=DIGEST:
        raise ValueError('archive')
    books = {}
    with zipfile.ZipFile(path) as z:
        for name in sorted(z.namelist()):
            if not name.startswith('alt-results/') or name.endswith('/results.json'):
                continue
            d=json.loads(z.read(name))
            bars=d['bars']
            if [r['time'] for r in bars]!=list(range(T0,T0+STEP*END,STEP)):
                raise ValueError(name)
            funding={int(t):float(f) for t,f in d['rates'].items()}
            if len(funding) not in [180,360] or set(funding)!=set(range(T0,T0+STEP*END,STEP*(END//len(funding)))):
                raise ValueError('funding '+name)
            rates=np.array([funding.get(t['time'],0) for t in bars])
            o,h,c,v=np.array([[r[k] for r in bars] for k in ('open','high','close','volume')],float)
            if not np.isfinite([o,h,c,v,rates]).all() or min(o.min(),c.min())<=0 or (v<0).any():
                raise ValueError('input')
            signals=np.zeros(END,dtype=bool)
            # Rolling prior 96 observations exclude the signal bar.
            for i in np.flatnonzero((h[3:-1]>=1.02*o[:-4]) &
                                    (c[3:-1]<o[3:-1]) &
                                    (c[3:-1]<=.995*h[3:-1]))+4:
                if i>=BEGIN and v[i-1]>=1.5*np.median(v[i-97:i-1]):
                    signals[i]=True
            books[Path(name).stem]=(o,c,rates,signals)
    if len(books)!=46:
        raise ValueError('universe')
    return list(books),[np.stack(x,axis=1) for x in zip(*books.values())]

def weights(closes,t):
    # t-1 is the last fully closed bar. 337 hourly endpoints, 336 returns.
    if t<2*WEEK+1:
        raise ValueError('warmup')
    logret=np.diff(np.log(closes[t-2*WEEK-1:t:4]),axis=0)
    vol=logret.std(axis=0,ddof=1)
    if len(logret)!=336 or np.any(vol<=0) or not np.isfinite(vol).all():
        raise ValueError('volatility')
    corr=np.maximum(np.corrcoef(logret.T),0)
    np.fill_diagonal(corr,0)
    score=1/(vol*(1+corr.sum(axis=1)/(len(vol)-1)))
    return score/score.sum()

def size(weight,signals,held,equity,fee):
    want=weight*min(BUDGET,max(equity,0))*signals*(held==0)
    room=max(0,min(BUDGET,equity)-held.sum())
    if not want.sum():
        return want
    return want*min(1.,room/((1+fee)*want.sum()))

def replay(names,market,schedule,method,factor):
    o,_,rates,signals=market
    fee=.0007*factor
    cash=peak=BUDGET
    dd=cost=funding=exposure=0.
    n=len(names)
    due=np.full(n,-1)
    qty=np.zeros(n)
    entry=np.zeros(n)
    paid=np.zeros(n)
    by_week=np.zeros(len(schedule))
    by_coin=np.zeros(n)
    count=0
    for i in range(BEGIN,END):
        price=o[i]
        week=(i-BEGIN)//WEEK
        charge=qty*price*rates[i]
        cash-=charge.sum()
        paid+=charge
        funding+=charge.sum()
        closed=due==i
        if closed.any():
            gain=qty[closed]*(price[closed]-entry[closed])
            fees=qty[closed]*price[closed]*fee
            cash+=gain.sum()-fees.sum()
            cost+=fees.sum()
            net=gain-fees-paid[closed]
            by_week[(i-HOLD-BEGIN)//WEEK]+=net.sum()
            by_coin[closed]+=net
            count+=int(closed.sum())
            qty[closed]=0
            paid[closed]=0
        equity=cash+qty@(price-entry)
        if i+HOLD<END and signals[i].any():
            amounts=size(schedule[week],signals[i],qty*price,equity,fee)
            active=amounts>0
            qty[active]=amounts[active]/price[active]
            entry[active]=price[active]
            due[active]=i+HOLD
            paid[active]=amounts[active]*fee
            fees=amounts.sum()*fee
            cash-=fees
            equity-=fees
            cost+=fees
        peak=max(peak,equity)
        dd=max(dd,1-equity/peak)
        exposure=max(exposure,float(qty@price/equity))
    if qty.any() or not np.allclose([by_coin.sum(),by_week.sum()],cash-BUDGET,atol=1e-8,rtol=0):
        raise ValueError('account')
    net=cash-BUDGET
    return dict(method=method,factor=factor,closed=count,net=round(net,6),
                dd_pct=round(100*dd,6),peak_exposure_pct=round(100*exposure,6),
                cost=round(cost,6),funding_paid=round(funding,6),
                ex_week=round(net-max(0.,by_week.max()),6),
                ex_asset=round(net-max(0.,by_coin.max()),6),
                positive_weeks=int(sum(by_week>0))),by_week,by_coin

def write(file,rows):
    with (HERE/file).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

def run(path):
    names,data=read(path)
    starts=list(range(BEGIN,END,WEEK))
    static=np.full((6,len(names)),1/len(names))
    moving=np.stack([weights(data[1],t) for t in starts])
    write('weights.csv',[{'week':stamp(t),**dict(zip(names,np.round(w,10)))} for t,w in zip(starts,moving)])
    rows=[]; contributions=[]
    for fac in (1,2):
        for method,schedule in [('equal',static),('dynamic',moving)]:
            summary,weeks,coins=replay(names,data,schedule,method,fac)
            rows.append(summary)
            for kind,keys,values in [('entry_week',map(stamp,starts),weeks),('asset',names,coins)]:
                contributions.extend(dict(method=method,factor=fac,group=kind,key=k,net=round(v,8)) for k,v in zip(keys,values))
    write('summary.csv',rows)
    write('contributions.csv',contributions)

if __name__=='__main__':
    run(sys.argv[1])
