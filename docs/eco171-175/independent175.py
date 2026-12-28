"""ECO172-173. Independent ledger replay of 21 closed ALGO trades at model times."""
import json
from decimal import Decimal as D
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
root=Path(__file__).resolve().parents[1]
def local(t):
    return datetime.fromtimestamp(t/1000,ZoneInfo('Europe/Vienna')).isoformat()
def require(b):
    if not b: raise ValueError('inconsistent paper evidence')
def close(a,b):
    require(abs(a-b)<D('1e-8'))
def read():
    result={}
    for h,num in ((60,7),(120,6),(240,5),(480,3)):
        name='v12-algo-'+('paper' if h==60 else str(h))
        paths=[f for part in ('raw80','raw130') for f in (root/part/name).glob('*.json')]
        if h==120: paths.append(root/'raw155/52287564082-1.json')
        if h==240: paths.append(root/'raw160/delta.json')
        for f in sorted(paths):
            for r in json.loads(f.read_bytes(),parse_float=D):
                if r['action']!='exit':continue
                t,u=r['at'],r['exit_time']
                require(1796083200000<=t<u<1798758000000 and u-t==h*60000 and (h,t) not in result)
                cost=r['qty']*r['entry']
                sale=r['qty']*r['price']
                close(cost*D('.0007'),r['entry_fee'])
                close(sale*D('.0007'),r['exit_fee'])
                close(sale-cost,r['gross'])
                debit=cost+r['entry_fee']
                proceeds=sale-r['exit_fee']-r['funding']
                close(proceeds-debit,r['net'])
                result[h,t]=(u,debit,proceeds)
        require(sum(k==h for k,_ in result)==num)
    return result
def cashbook(rows,terms):
    selected={(h,t):v for (h,t),v in rows.items() if h in terms}
    starts=sorted({t for h,t in selected})
    trace=[]
    # Holding intervals [start,end), funding recognized at exit, no margin.
    for t in starts:
        gross=sum(d for (_,a),(z,d,p) in selected.items() if a<=t<z)
        realized=sum(p-d for (z,d,p) in selected.values() if z<=t)
        trace.append((t,gross,realized,gross-realized))
    pk=max(trace,key=lambda x:x[1].quantize(D('.00000001')))
    worst=max(trace,key=lambda x:x[3].quantize(D('.00000001')))
    return dict(count=len(selected),unique=len(starts),peak=pk[1],peak_at=local(pk[0]),minimum=worst[3],minimum_at=local(worst[0]),
                net=sum(p-d for z,d,p in selected.values()))
def run():
    r=read()
    portfolios={'+'.join(map(str,terms)):cashbook(r,terms) for terms in ((60,),(120,),(240,),(480,),(120,240),(60,120,240,480))}
    shared={}
    for t in sorted({t for h,t in r if h==240}):
        a,b=[r[h,t] for h in (120,240)]
        close(a[1],b[1])
        x,y=a[2]-a[1],b[2]-b[1]
        shared[local(t)]=dict(net120=x,net240=y,joint=x+y,difference=y-x)
    return dict(portfolios=portfolios,shared=shared)
if __name__=='__main__':print(json.dumps(run(),default=str,indent=2))
