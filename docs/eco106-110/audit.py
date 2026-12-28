from accounts import load,require,D,Path,json
import csv,hashlib,zipfile
from datetime import datetime
from statistics import median
from math import ceil
from scipy.stats import binom
root=Path(__file__).resolve().parents[1]
def read(p):return load(root/p)
def partial():
    a=list(csv.DictReader((root/'raw80/v2.csv').read_text().splitlines()))
    require(len(a)==len({r['Einstieg Wien'] for r in a})==14)
    def split(g):
        rows=[r for r in a if ('Datenlücke' in r['Auslöser'])==g]
        return dict(n=len(rows),net=sum(D(r['Netto USD'].replace(',','.')) for r in rows),cost=sum(D(r['Kosten USD'].replace(',','.')) for r in rows))
    return dict(gaps=split(True),other=split(False),last=a[-1]['Ausstieg Wien'],current=None)
def gold():
    rows=read('raw110/gold.json')
    require(rows==read('raw95/gold.json') and len(rows)==5)
    out={}
    for sym in ['XAU/USD','XAU/USDT']:
        tr=[r for r in rows if r['symbol']==sym]
        require(len({(r['agentId'],r['openedAt'],r['entryPrice']) for r in tr})==1)
        require(len({r['closedAt'] for r in tr})==len(tr))
        net=turn=days=0
        for r in tr:
            require(r['demo'] and r['side']=='short' and r['fees']==0 and '2026-12'<=r['openedAt']<r['closedAt']<'2026-12-29')
            a,b=r['quantity']*r['entryPrice'],r['quantity']*r['exitPrice']
            require(abs(a-b-r['realizedPnl'])<D('1e-8'))
            elapsed=datetime.fromisoformat(r['closedAt'])-datetime.fromisoformat(r['openedAt'])
            days+=a*D(str(elapsed.total_seconds()))/86400
            net+=a-b
            turn+=a+b
        left=net-turn*D('.0014')
        out[sym]=dict(legs=len(tr),gross=net,notional_days=days,after14=left,
                      financing_break_even_bp_per_day_after14=left*10000/days,actual_financing=None)
    return out
def execution():
    a=read('clock56.json')
    d=read('depth105.json')['rows']
    require(len(a)==len(d)==4)
    delays=[]
    for x,y in zip(a,d):
        require(x['T']==y['t'] and x['receipt'] is x['order'] is None and x['signal'])
        delays.append(dict(log_delay_ms=x['T']-x['start'],book_delay_ms=y['buy']-x['T'],
                           budget_left=D(1000)-D(y['debit']),stress_left=D(1000)-D(y['stress_debit'])))
    w=read('raw100/wld-breakout-forward.json')
    rows=w['accounts']['baseline']['ledger']
    require(not w['orders_placed'] and len(rows)==18)
    lag=[x['signal_observed_ms']-x['entry_ms'] for x in rows]
    require(all(x['entry_ms']<=x['signal_observed_ms']<=x['entry_receipt_ms']<1798761600000 for x in rows))
    touches=[]
    for i,day in [(6,17),(16,22)]:
        x=rows[i-1]
        name='WLD-USDT-SWAP-trades-2026-12-'+str(day)
        first=None
        with zipfile.ZipFile(root/'raw95'/(name+'.zip')) as z,z.open(name+'.csv') as f:
            next(f)
            for line in f:
                sym,tid,side,price,qty,ts=line.strip().split(b',')[:6]
                t=int(ts)
                if x['entry_ms']<=t<x['exit_bar_ms']+1800000:
                    require(sym==b'WLD-USDT-SWAP')
                    if (D(price.decode())-x['entry_fill'])*x['side']<=-x['entry_fill']/50:
                        first=min(t,first) if first else t
        require(x['signal_observed_ms']<first<x['entry_receipt_ms'])
        touches.append(dict(n=i,first=first,lead_ms=x['entry_receipt_ms']-first))
    return dict(algo=delays,wld_pre_observation=sum(t>0 for t in lag),lag_ms=[min(lag),median(lag),max(lag)],stops=touches,actual_fills=None)
def lock():
    f=root/'raw105/freeze-183/freeze.json'
    require(hashlib.sha256(f.read_bytes()).hexdigest()=='839b9264ba5d11698433c5faf2b667fe0f015256952c5dddc0fb204315aa4dde')
    sources=list(csv.DictReader((root/'raw105/obs/sources.csv').read_text().splitlines()))
    require(len(sources)==len(set(r['id'] for r in sources))==10 and all(r['access']=='blocked' for r in sources))
    return dict(unselected=[r['id'] for r in sources if r['provider']=='unselected'],approved=False)
def design(k,p):
    # Fixed independent Bernoulli planning assumption only. No observed returns.
    import numpy as np
    n=np.arange(50,3001)
    c=binom.isf(.05/k,n,.5)+1
    ix=np.flatnonzero(binom.sf(c-1,n,p)>=.8)[0]
    t,m=int(n[ix]),int(c[ix])
    require(binom.sf(m-1,t,.5)<=.05/k<binom.sf(m-2,t,.5))
    return dict(K=k,p=p,days=t,wins=m,years_at_60_75_100=[ceil(t/r) for r in (60,75,100)],
                power_at_91=float(binom.sf(binom.isf(.05/k,91,.5),91,p)))
if __name__=='__main__':
    print(json.dumps(dict(V2=partial(),gold=gold(),execution=execution(),lock=lock(),
          planning=[design(k,p) for k in (178,1000,5000) for p in (.65,.60,.55)]),default=str,indent=2))
