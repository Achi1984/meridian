"""#2620 ALGO. No online code or current quotes."""
from pathlib import Path
from statistics import median
from datetime import datetime,timezone
import sys,math,json,csv
from collections import defaultdict
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'m19'))
from ledger import guard,settle,save
from replay import STEP,END
START=1609459200000
CUT=1704067200000
def load(root):
    guard()
    d=json.loads((root/'ALGO_bars.json').read_text())
    b=d['bars']
    r={int(k):v for k,v in d['rates'].items()}
    if [x['time'] for x in b]!=list(range(START,END,STEP)):raise ValueError('grid')
    guard(*r)
    full=json.loads((root/'ALGO.json').read_text())
    begin=full['bars'][0]['time']
    if b[-len(full['bars']):]!=full['bars'] or sorted(map(int,full['rates']))!=list(range(begin,END,32*STEP)) or any(r[int(t)]!=x for t,x in full['rates'].items()):raise ValueError('funding')
    return b,r,begin
def pressure(root,window=15):
    result=[]
    for kind in ('spot','perp'):
        guard()
        interval=15 if window%15==0 else 1
        with np.load(root/('ALGO_'+kind+('_1m' if interval==1 else '')+'.npz')) as z:
            if not np.array_equal(z['time'],np.arange(START,END,60000*interval)):raise ValueError('time')
            size=window//interval
            v=z['volume']
            buy=z['buy']
            stop=np.arange(15//interval,len(v)+1,15//interval)
            ok=stop>=size
            stop=stop[ok]
            def roll(x):
                # sum only the last window to avoid accumulated rounding along the time axis
                return sum(x[stop-j] for j in range(1,size+1))
            good=roll((v<=0).astype(int))==0
            frac=np.full((END-START)//STEP,np.nan)
            frac[np.where(ok)[0][good]]=roll(buy)[good]/roll(v)[good]
            result.append(frac)
    return result

def candidates(b):
    ans={}
    for i in range(100,len(b)):
        p=b[i-1]
        long=p['high']>=1.02*b[i-4]['open'] and p['close']<p['open'] and p['close']<=.995*p['high']
        short=p['low']<=.98*b[i-4]['open'] and p['close']>p['open'] and p['close']>=1.005*p['low']
        if (long or short) and p['volume']>=1.5*median(q['volume'] for q in b[i-97:i-1]):
            ans[i]=1 if long else -1
    return ans
def select(raw,sp,pp):
    return {i:d for i,d in raw.items() if d*(pp[i-1]-.5)>0 and d*(sp[i-1]-.5)<=0}
def trim(x,k):
    return sum(sorted([v for v in x if v>0],reverse=True)[:k])
def metrics(ts):
    net=[t['net'] for t in ts]
    w=defaultdict(float)
    for t in ts:w[datetime.fromtimestamp(t['entry']/1000,timezone.utc).isocalendar()[:2]]+=t['net']
    return dict(n=len(ts),wins=sum(x>0 for x in net),net=round(sum(net),6),no3=round(sum(net)-trim(net,3),6),
                no5w=round(sum(net)-trim(w.values(),5),6),fees=round(sum(x['fees'] for x in ts),6),
                funding=round(sum(x['funding'] for x in ts),6),missing=sum(t['missing']>0 for t in ts))
def simulate(b,r,sig,begin,end,mode,bps,name,delay=0,quotes=None,price_only=False):
    guard(begin,end-1)
    first=(begin-START)//STEP
    cash=peak=1000.
    trades=[]
    dd=0
    free=0
    for i,side in sig.items():
        if i<first+100 or (mode!='both' and side!=(1 if mode=='long' else -1)):continue
        origin=b[i]['time']
        a=origin+delay*60000
        z=a+16*STEP
        if a<free or z>=end or cash<=0:continue
        if delay%15:
            prices=quotes[origin]
            px,ex=prices[a],prices[z]
        else:
            px,ex=b[(a-START)//STEP]['open'],b[(z-START)//STEP]['open']
        qty=min(1000.,cash)/px
        times=list(range(origin+(delay//15+1)*STEP,z+1,STEP))
        due=[t for t in times if (t-START)%(32*STEP)==0]
        missing=sum(t not in r for t in due)
        if missing and not price_only:raise ValueError('unresolved funding')
        events=[] if price_only else [(t,b[(t-START)//STEP]['open'],r[t]) for t in due]
        gross,fees,fund,net=settle(side,qty,a,z,px,ex,events,bps)
        for t in [a]+[v for v in times if v<z]+[z]:
            mark=px if t==a else b[(t-START)//STEP]['open'] if t<z else ex
            eq=cash+side*qty*(mark-px)-qty*px*bps/1e4-sum(side*qty*p*f for u,p,f in events if u<=t)
            if t==z:eq=cash+net
            peak=max(peak,eq)
            dd=max(dd,1-eq/peak)
        trades.append(dict(run=name,entry=a,exit=z,side=side,net=net,gross=gross,fees=fees,funding=fund,
                           missing=missing,qty=qty,entry_px=px,exit_px=ex))
        cash+=net
        free=z
    return dict(run=name,dd_pct=round(dd*100,6),**metrics(trades)),trades
def run(root,out):
    guard()
    out.mkdir(exist_ok=True,parents=True)
    b,r,start=load(root)
    raw=candidates(b)
    sig=select(raw,*pressure(root))
    results=[]; logs=[]; years=[]
    for label,a,z in [('full',start,END),('older',start,CUT),('repeat',CUT,END),('early_exFunding',START,start),('2021_exFunding',START,1640995200000)]:
        for mode in ('long','short','both'):
            for c in (7,14):
                name=f'{label}_{mode}_{c}'
                row,ts=simulate(b,r,sig,a,z,mode,c,name,price_only=a<start)
                results.append(row); logs.extend(ts)
                for year in sorted(set(datetime.fromtimestamp(t['entry']/1000,timezone.utc).year for t in ts)):
                    part=[x for x in ts if datetime.fromtimestamp(x['entry']/1000,timezone.utc).year==year]
                    years.append(dict(run=name,year=year,**metrics(part)))
    for k,data in [('runs',results),('trades',logs),('years',years)]:save(out/(k+'.csv'),data)
    for x in results:
        if x['run']=='repeat_long_7' and abs(x['net']-731.741673)>.00001: raise ValueError('M19.24')
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
