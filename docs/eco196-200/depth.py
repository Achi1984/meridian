"""One fixed operational audit. No network, orders or trading signals."""
import csv,gzip,hashlib,json,sys
from pathlib import Path
from decimal import Decimal as D
from datetime import datetime,timezone
root=Path(__file__).resolve().parents[1]
def read(p):return json.loads((root/p).read_bytes(),parse_float=D)
def need(x,message):
    if not x:raise ValueError(message)
def sha(b):return hashlib.sha256(b).hexdigest()
fee=D('0.0007')
def scan(folder,t):
    name,end,nxt,pin=read(folder+'/index.json')[str(t)]
    day=datetime.fromtimestamp(t/1000,timezone.utc).date().isoformat()
    need(day.startswith('2026-12-') and name==f'ALGO-USDT-SWAP-L2orderbook-400lv-{day}.tar.gz','source')
    data=(root/f'{folder}/{t}.gz').read_bytes()
    need(sha(data)==pin and t+1000<end<nxt,'integrity')
    levels={'bids':{},'asks':{}}
    prior=0
    for line in gzip.decompress(data).splitlines():
        e=json.loads(line)
        ts=int(e['ts'])
        need(e['instId']=='ALGO-USDT-SWAP' and ts>=prior,'timeline')
        if ts>end:
            need(ts==nxt and prior==end,'boundary')
            break
        need(e['action']==('update' if prior else 'snapshot') and (ts<=t+1000 or ts==end),'sequence')
        for side,book in levels.items():
            for p,q,*_ in e[side]:
                px,v=D(p),D(q)
                need(px>0 and v>=0 and v==int(v),'level')
                if v:book[px]=int(v)
                else:book.pop(px,None)
        prior=ts
    else:raise ValueError('incomplete')
    need(max(levels['bids'])<min(levels['asks']),'crossed')
    return end,levels
from statistics import median
def budget(asks):
    cash=D(1000)
    q=0
    for i,p in enumerate(sorted(asks),1):
        block=p*10*asks[p]
        if cash>=block*(1+fee):q+=asks[p]
        elif cash>0:q+=int(cash//(p*10*(1+fee)))
        cash-=block*(1+fee)
        if cash<=-1000*fee:return q,i
    raise ValueError('insufficient displayed notional')
def sweep(levels,q,buy):
    need(q>0 and type(q)==int,'lots')
    v=D(0)
    for i,p in enumerate(sorted(levels,reverse=not buy),1):
        n=min(levels[p],q)
        v+=n*p*10
        q-=n
        if not q:return v,i,p
    raise ValueError('insufficient contracts')
def measure(a,b,q):
    ask,bid=min(a['asks']),max(a['bids'])
    ask2,bid2=min(b['asks']),max(b['bids'])
    buy,l,w=sweep(a['asks'],q,True)
    sell,m,v=sweep(b['bids'],q,False)
    n=10*q
    spread=(ask-bid)*n/2
    dep=buy-ask*n
    spread2=(ask2-bid2)*n/2
    dep2=bid2*n-sell
    fees=(buy+sell)*fee
    total=spread+dep+spread2+dep2+fees
    need(min(spread,dep,spread2,dep2)>=0 and total==buy-sell+(bid2+ask2-ask-bid)*n/2+fees,'reconcile')
    return dict(lots=q,ask=ask,bid=bid,ask_levels=l,bid_levels=m,buy=buy,sell=sell,
        buy_fee=buy*fee,sell_fee=sell*fee,ask_last=w,bid_last=v,buy_vwap=buy/n,sell_vwap=sell/n,
        buy_half=spread,sell_half=spread2,buy_depth=dep,sell_depth=dep2,
        buy_depth_bp=dep*10000/(ask*n),sell_depth_bp=dep2*10000/(bid2*n),
        buy_cost=spread+dep+buy*fee,half_spreads=spread+spread2,depth=dep+dep2,
        fees=fees,total=total,total_bp=total*10000/((ask+bid)*n/2),double_fee=total+fees)
def table(name):return list(csv.DictReader((root/name).read_text().splitlines()))
def run():
    need(sha((Path(__file__).parent/'protocol.md').read_bytes())=='a815f512dca4ae8f3dd92c2e18d421c7de60740331761d62c83bb72a1f70a4f2','protocol')
    spec=read('l235/ALGO-spec.json')['data'][0]
    need(spec['instId']=='ALGO-USDT-SWAP' and spec['lotSz']==spec['minSz']=='1' and spec['ctVal']=='10','spec')
    out=[]
    prev={(int(x['h']),int(x['t'])):x for x in read('verify200/result.json')}
    old={(int(x['minutes']),int(x['n'])):x for x in table('ALGO170.csv')}
    for r in table('ALGO165.csv'):
        h,n,t=map(int,(r['minutes'],r['n'],r['entry_ms']))
        if h not in (120,240):continue
        ref=prev.pop((h,t))
        x=old[h,n]
        key=dict(h=h,n=n,t=t)
        if ref['book_ms'] is None:
            need(t==1798449300000 and x['status']=='missing','missing')
            out.extend(dict(**key,kind=k,status='missing') for k in ('static','paired'))
            continue
        end,a=scan('raw195',ref['inputs_by_ms'])
        q,i=budget(a['asks'])
        y=dict(**key,kind='static',status='ok',inputs_by_ms=ref['inputs_by_ms'],book_ms=end,ask_levels_1000=i,**measure(a,a,q))
        need(all(D(y[k])==D(v) for k,v in ref.items()),'independent replay')
        need(y['buy']+y['buy_fee']<=1000,'budget')
        out.append(y)
        ta,a=scan('raw120' if h==240 else 'raw165/books',int(r['entry_log']))
        tb,b=scan('raw125' if h==240 else 'raw165/books',int(r['exit_log']))
        z=dict(**key,kind='paired',status='ok',book_ms=ta,exit_ms=tb,funding=D(x['funding']),**measure(a,b,int(x['lots'])))
        need(ta==int(x['entry_ms']) and tb==int(x['exit_ms']) and x['status']=='paired','times')
        need(all(z[k]==D(x[k]) for k in ('buy','sell','fees')),'old ledger')
        need(z['sell']-z['buy']-z['fees']-z['funding']==D(x['net']),'net')
        out.append(z)
    need(not prev and len(out)==22,'coverage')
    return out
def report(rows):
    for k in ('static','paired'):
        for h in (120,240,0):
            s=[r for r in rows if r['kind']==k and r['status']=='ok' and (not h or r['h']==h)]
            print(k,h,len(s))
            for f in ('ask_levels','bid_levels','buy_depth','buy_depth_bp','buy_cost','half_spreads','depth','fees','total','total_bp','double_fee'):
                v=[r[f] for r in s]
                print(f,*(round(D(x),5) for x in (min(v),median(v),max(v),sum(v))))
if __name__=='__main__':
    data=run()
    w=csv.DictWriter(sys.stdout,fieldnames=list(dict.fromkeys(k for r in data for k in r)),lineterminator='\n')
    w.writeheader()
    w.writerows(data)
    if '--report' in sys.argv:report(data)
