"""JB18. Run with python recheck.py /path/to/Meridian_ECO196-200.zip. No network."""
import hashlib,sys,csv,json,zipfile,gzip,io
from pathlib import Path
from decimal import Decimal as D
from statistics import median
OUT=Path(__file__).parent
def require(x):
    if not x:raise ValueError('inconsistent archived evidence')
src=Path(sys.argv[1])
require(hashlib.sha256(src.read_bytes()).hexdigest()=='793a6143e683c0cfbd491f83dc5f399ad7bc0f0bba09d7af632f07c2c8ffd44c')
z=zipfile.ZipFile(src)
def js(name):return json.loads(z.read(name),parse_float=D)
def table(name):return list(csv.DictReader(io.StringIO(z.read(name).decode())))
sym='ALGO-USDT-SWAP'
sp=js('l235/ALGO-spec.json')['data'][0]
require(sp['instId']==sym and sp['ctVal']=='10' and sp['lotSz']=='1')
fee=D('.0007')
rates={int(r['fundingTime']):D(r['realizedRate']) for r in js('fund40/ALGO-rates.json') if r['instId']==sym}
marks={r['t']:D(r['row'][1]) for r in js('fund40/marks.json') if r['symbol']=='ALGO' and r['kind']=='mark' and r['row'][-1]=='1'}
def look(folder,t):
    id=str(t)
    meta=js(folder+'/index.json')
    if id not in meta:
        require(1798416000000<=t<1798502400000)
        return None
    name,last,after,h=meta[id]
    buf=z.read(folder+'/'+id+'.gz')
    require(name.startswith(sym+'-') and hashlib.sha256(buf).hexdigest()==h)
    bids,asks={},{}
    old=0
    pre=None
    for line in gzip.decompress(buf).splitlines():
        r=json.loads(line)
        ts=int(r['ts'])
        require(r['instId']==sym and old<=ts<1798758000000 and r['action']==('update' if old else 'snapshot'))
        if old<=t<ts:
            require(old>0)
            pre=(t-old,sorted(asks.items()))
        if ts>t+1000 and old<=t+1000:require(ts==last)
        if ts>last:
            require(ts==after and old==last and last>t+1000 and pre and max(bids)<min(asks))
            return last,pre,sorted(asks.items()),sorted(bids.items(),reverse=True)
        for side,book in [('asks',asks),('bids',bids)]:
            for px,q,*_ in r[side]:
                p=D(px);size=int(q)
                require(p>0 and size>=0)
                if size:book[p]=size
                else:book.pop(p,None)
        old=ts
    raise ValueError('missing boundary')
def size(levels):
    cash=D(1000)
    lots=0
    for p,q in levels:
        unit=p*10*(1+fee)
        if unit*q>cash:return lots+int(cash//unit)
        lots+=q
        cash-=q*unit
    raise ValueError('insufficient sizing depth')
def fill(lv,q):
    value=D(0)
    for k,(px,count) in enumerate(lv,1):
        matched=min(q,count)
        value+=10*matched*px
        q-=matched
        if not q:return k,value
    raise ValueError('insufficient depth')
def key(r):return int(r['minutes']),int(r['n'])
paper={key(r):r for r in table('ALGO165.csv') if key(r)[0] in (120,240)}
l2={key(r):r for r in table('ALGO170.csv')}
eco={(int(r['h']),int(r['n'])):r for r in table('ALGO200.csv') if r['kind']=='paired'}
events={(int(r['h']),int(r['n']),r['side']):r for r in table('ALGO185.csv')}
require(len(paper)==11 and paper.keys()==eco.keys())
rows=[]
latest={}
for (h,n),r in sorted(paper.items()):
    mdl=int(r['entry_ms'])
    a,b=int(r['entry_log']),int(r['exit_log'])
    require(mdl<a<mdl+h*60000<b<1798758000000 and int(r['exit_ms'])==mdl+h*60000)
    for side in ('entry','exit'):
        ev=events[h,n,side]
        require(not ev['signal_received_ms'] and int(ev['model_ms'])+int(ev['model_to_result'])==int(r[side+'_log']))
    e=look('raw120' if h==240 else 'raw165/books',a)
    x=look('raw125' if h==240 else 'raw165/books',b)
    old=l2[h,n];ref=eco[h,n]
    row=dict(minutes=h,n=n,model_entry=mdl,paper=D(r['net']),entry_gap_ms=a-mdl,exit_gap_ms=b-mdl-h*60000,status='missing')
    rows.append(row)
    if not e or not x:
        require(e is x is None and old['status']==ref['status']=='missing')
        continue
    require(old['status']=='paired' and ref['status']=='ok' and latest.get(h,0)<e[0]<x[0])
    latest[h]=x[0]
    qty=size(e[1][1])
    require(qty==int(old['lots'])==int(ref['lots']) and int(old['sizing_ms'])==a-e[1][0])
    ea,xb=e[2],x[3]
    ks,buy=fill(ea,qty);kt,sell=fill(xb,qty)
    require(buy*(1+fee)<=1000 and buy==D(old['buy'])==D(ref['buy']) and sell==D(old['sell'])==D(ref['sell']))
    require(ks==int(ref['ask_levels']) and kt==int(ref['bid_levels']))
    midin=(ea[0][0]+e[3][0][0])/2
    midout=(xb[0][0]+x[2][0][0])/2
    fees=fee*(buy+sell)
    walk=(buy-10*qty*ea[0][0])+(10*qty*xb[0][0]-sell)
    spread=(ea[0][0]-midin+midout-xb[0][0])*10*qty
    funding=sum((rates[t]*marks[t]*10*qty for t in range((e[0]//28800000+1)*28800000,x[0]+1,28800000)),D(0))
    net=sell-buy-fees-funding
    require(net==D(old['net']) and fees+walk+spread==D(ref['total']) and funding==D(ref['funding']))
    row.update(status='replayed',lots=qty,entry_book=e[0],exit_book=x[0],entry_wait=e[0]-a,exit_wait=x[0]-b,ask_top_lots=ea[0][1],bid_top_lots=xb[0][1],ask_levels=ks,bid_levels=kt,fees=fees,walk=walk,spread=spread,funding=funding,cost=fees+walk+spread+funding,l2=net,delta=net-row['paper'])
with (OUT/'audit.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
for h in (120,240):
    group=[r for r in rows if r['minutes']==h and r['status']=='replayed']
    print(h,len(group),'of',sum(r['minutes']==h for r in rows),{k:str(sum(r[k] for r in group)) for k in ('paper','l2','delta','cost')})
    print('top coverage',sum(r['ask_top_lots']>=r['lots'] for r in group),sum(r['bid_top_lots']>=r['lots'] for r in group))
    for k in ('ask_levels','bid_levels','entry_gap_ms','exit_gap_ms','entry_wait','exit_wait'):
        v=[r[k] for r in group];print(k,min(v),median(v),max(v))
