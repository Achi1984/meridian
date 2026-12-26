"""M19.19–28, frozen research #2615. Historical inputs only."""
from pathlib import Path
import sys, csv, json, hashlib, math
from collections import defaultdict
from datetime import datetime, timezone
from statistics import median
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'m19'))
from ledger import guard, settle, save
from replay import STEP, END, signals

def utc(year,month=1,day=1):
    return int(datetime(year,month,day,tzinfo=timezone.utc).timestamp()*1000)
FIRST=utc(2024)
STARTS={'ALGO':FIRST,'ETH':FIRST,'ENA':utc(2025,10)}
D=96
N=(END-FIRST)//STEP
FILTERS=('base','bull','rv','accel','negative','negative_recovery','spot','perp','both','spot_only','perp_only')
def lag(a,k):
    out=np.full(len(a),np.nan)
    out[k:]=a[:-k]
    return out

def regime(btc,eth):
    series=[np.log(x.astype(float)) for x in (btc,eth)]
    bull=np.logical_and.reduce([x>lag(x,D) for x in series])
    cs=np.cumsum(sum(np.diff(x,prepend=x[0])**2 for x in series)/2)
    rv=cs-lag(cs,D)
    prior=(lag(cs,D)-lag(cs,8*D))/7
    growing=(rv>prior)&(rv>lag(rv,D))
    return dict(bull=bull,rv=growing,accel=growing&((rv-2*lag(rv,D)+lag(rv,2*D))>0),variance=rv)

def load_np(folder,s,v):
    guard()
    with np.load(folder/f'{s}_{v}.npz',allow_pickle=False) as z:
        a={k:z[k] for k in ('time','open','close','volume','buy')}
    a={k:v[a['time']>=STARTS.get(s,FIRST)] for k,v in a.items()}
    if not np.array_equal(a['time'],np.arange(STARTS.get(s,FIRST),END,STEP)): raise ValueError('time')
    if not all(x.shape==a['time'].shape and np.all(np.isfinite(x)) for x in a.values()): raise ValueError('alignment')
    if np.any((a['buy']<0)|(a['buy']>a['volume']+1e-8)|(a['close']<=0)): raise ValueError('quote')
    return a

def read(folder):
    guard()
    for name,pin in json.loads(Path(__file__).with_name('inputs.json').read_text()).items():
        guard()
        if hashlib.sha256((folder/name).read_bytes()).hexdigest()!=pin: raise ValueError(name)
    reg=regime(*(load_np(folder,s,'perp')['close'] for s in ('BTC','ETH')))
    books={}
    for s,first in STARTS.items():
        guard()
        data=json.loads((folder/(s+'.json')).read_text())
        b=data['bars']
        r={int(t):float(x) for t,x in data['rates'].items()}
        times=[x['time'] for x in b]
        guard(*times,*r)
        if times!=list(range(first,END,STEP)) or not r or not set(r)<=set(times): raise ValueError('calendar')
        off=(first-FIRST)//STEP
        v=[x['volume'] for x in b]
        spot,perp=(load_np(folder,s,kind) for kind in ('spot','perp'))
        flags={}
        latest=None
        raw=set(signals(b,v))
        for i,t in enumerate(times):
            # Funding at entry is not yet a decision input.
            if i in raw:
                k=off+i-1
                buy,urgent=(a['buy'][i-1]>.5*a['volume'][i-1] for a in (spot,perp))
                known=all(a['volume'][i-1]>0 for a in (spot,perp))
                neg=latest is not None and latest<0
                flags[i+off]=dict(base=True,bull=reg['bull'][k],rv=reg['rv'][k],accel=reg['accel'][k],
                    negative=neg,negative_recovery=neg and b[i-1]['close']>b[i-5]['close'],
                    spot=buy,perp=urgent,both=buy and urgent,spot_only=known and buy and not urgent,
                    perp_only=known and urgent and not buy)
            if t in r: latest=r[t]
        books[s]=(b,r,off,flags)
    return books,reg

def dynamic(b,i):
    if i+16>=len(b): return None
    peak=0.
    for k in range(i,i+16):
        close=b[k]['close']
        peak=max(peak,close)
        if peak>=1.02*b[i]['open'] and close<=.99*peak:
            if close<b[k-4]['close'] or b[k]['volume']<median(x['volume'] for x in b[k-96:k]): return k+1
    return i+16

def efficiency(rows):
    hours=sum(x['notional']*(x['exit']-x['entry'])/3600000 for x in rows)
    return hours,1000*sum(x['net'] for x in rows)/hours if hours else None

def trim(a,n):
    return sum(sorted([x for x in a if x>0],reverse=True)[:n])

def summarize(rows):
    w=defaultdict(float)
    for x in rows:
        w[datetime.fromtimestamp(x['entry']/1000,timezone.utc).isocalendar()[:2]]+=x['net']
    total=sum(x['net'] for x in rows)
    h,e=efficiency(rows)
    return dict(n=len(rows),win=sum(x['net']>0 for x in rows),net=round(total,6),
        no3=round(total-trim([x['net'] for x in rows],3),6),no5w=round(total-trim(w.values(),5),6),
        notional_hours=round(h,4),net_per_1000h=round(e,6) if e is not None else '')

def simulate(books,rule,cost,cap=1000,reserve=0,trail=False):
    guard()
    agenda=defaultdict(list)
    for s,(_,_,_,flags) in books.items():
        for i,x in flags.items():
            if x[rule]:agenda[i].append(s)
    cash=peak=1000.
    positions={}
    closed=[]
    dd=0.
    denied=early=pending=0
    for i in range(N):
        if not positions and i not in agenda:continue
        for s in list(positions):
            b,r,off,_=books[s]
            k,j,q,px,paid=positions[s]
            m=i-off
            mark=b[m]
            paid+=q*mark['open']*r.get(mark['time'],0)
            if j==m:
                events=[(x['time'],x['open'],r[x['time']]) for x in b[k:j+1] if x['time'] in r]
                gross,fees,fund,net=settle(1,q,b[k]['time'],mark['time'],px,mark['open'],events,cost)
                if abs(paid+fund)>1e-8: raise ValueError('funding')
                closed.append(dict(symbol=s,entry=b[k]['time'],exit=mark['time'],notional=q*px,
                                  gross=gross,fees=fees,funding=fund,net=net))
                early+=int(j-k<16)
                cash+=net
                del positions[s]
            else: positions[s]=(k,j,q,px,paid)
        new=[s for s in agenda.get(i,[]) if s not in positions]
        if new and i+16>=N:
            pending+=len(new)
            new=[]
        if new:
            locked=sum(q*p*(1+cost/1e4)+paid for k,j,q,p,paid in positions.values())
            amount=min(cap,max(0.,cash-reserve-locked)/len(new))
            if amount<1e-8: denied+=len(new)
            else:
                for s in sorted(new):
                    b,_,off,_=books[s]
                    k=i-off
                    px=b[k]['open']
                    positions[s]=(k,dynamic(b,k) if trail else k+16,amount/px,px,0.)
        equity=cash+sum(q*(books[s][0][i-books[s][2]]['open']-p)-paid-q*p*cost/1e4 for s,(k,j,q,p,paid) in positions.items())
        peak=max(peak,equity)
        dd=max(dd,1-equity/peak)
    summary=summarize(closed)
    if positions or abs(cash-1000-summary['net'])>1e-6: raise ValueError('account')
    return dict(coins='_'.join(books),rule=rule,bps=cost,cap=cap,reserve=reserve,trail=int(trail),
        dd=round(100*dd,5),denied=denied,early=early,pending=pending,**summary),closed

def run(folder,out):
    guard()
    out.mkdir(exist_ok=True,parents=True)
    books,reg=read(folder)
    summary,years,windows,logs=[],[],[],[]
    for s in STARTS:
        for endyear in (2024,2025,2026):
            end=(utc(endyear,12,21)-FIRST)//STEP
            for label,a,z in [('prior',end-365*D,end-60*D),('last60',end-60*D,end)]:
                a=max(a,books[s][2],0)
                if a>=z:continue
                hit=[i for i in books[s][3] if a<=i<z]
                windows.append(dict(symbol=s,year=endyear,period=label,days=(z-a)//D,signals=len(hit),
                    **{k:round(sum(bool(books[s][3][i][k]) for i in hit)/len(hit),5) if hit else '' for k in FILTERS[1:]},
                    mean_daily_vol_pct=round(float(np.nanmean(np.sqrt(reg['variance'][a:z])))*100,4)))
    common=None
    def record(*args):
        row,ts=simulate(*args)
        run_id=len(summary)
        summary.append(dict(id=run_id,**row))
        logs.extend(dict(id=run_id,**t) for t in ts)
        for year in (2024,2025,2026):
            for key,lo,hi in [('calendar',utc(year),min(END,utc(year,12,31)+D*STEP)),
                             ('prior',utc(year,12,21)-365*D*STEP,utc(year,12,21)-60*D*STEP),
                             ('last60',utc(year,12,21)-60*D*STEP,utc(year,12,21))]:
                if hi<=max(FIRST,min(STARTS[s] for s in args[0])) or (args[0] is common and hi<=STARTS['ENA']): continue
                years.append(dict(id=run_id,year=year,period=key,**summarize([x for x in ts if lo<=x['entry']<hi])))
    for s in STARTS:
        for rule in FILTERS:
            for c in (7,14):record({s:books[s]},rule,c)
    for cost in (7,14):
        for cap in (50,100,150,250,500):
            for reserve in (0,250):
                for trail in (False,True):record(books,'base',cost,cap,reserve,trail)
    # Matched-start sensitivity: retain all pre-entry information, reset balance.
    common={s:(b,r,off,{i:x for i,x in flags.items() if i>=books['ENA'][2]})
            for s,(b,r,off,flags) in books.items()}
    for cost in (7,14):
        for cap in (50,100,150,250,500):
            for reserve in (0,250):
                for trail in (False,True):
                    record(common,'base',cost,cap,reserve,trail)
                    summary[-1]['rule']='common_start'
    for name,data in [('runs',summary),('years',years),('conditions',windows),('journal',logs)]:
        save(out/(name+'.csv'),data)
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
