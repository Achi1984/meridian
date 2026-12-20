"""Offline-only maker attribution. Reads immutable time bounds from a read-only ledger."""
import json, math, os, sqlite3, sys, time
from types import FunctionType
from engine import Bot,LOT,executable,fill,mid,signals
from maker import Maker,MAKER_FEE
from maker_volume import VolumeMaker
from sentinel import veto
from shadow import features

def maker_gate(h,d,b):
    reason=veto(h,d,b)
    if reason!='Kosten':
        return reason
    e=h[-1]
    probe=Bot('size')
    probe.cash=b.cash
    probe.enter(e,d)
    q=probe.pos['qty']
    px=e['bids' if d==1 else 'asks'][0][0]
    exit_px,fee,_,_=fill(e,-d,q)
    cost=abs(px-exit_px)+fee/q+px*MAKER_FEE
    prices=list(map(mid,h))
    return 'Kosten' if max(prices)-min(prices)<2*cost else None

def ahead(e,d,px):
    return next((q for p,q in e['bids' if d==1 else 'asks'] if p==px),None)

class Lab(VolumeMaker):
    def __init__(self,queue,gate,cache):
        super().__init__()
        self.queue=queue
        self.extra=0
        self.ahead=self.initial=None
        self.printed=0.
        self.details=[]
        def cached(h):
            key=h[-1]['symbol']
            if key not in cache:
                cache[key]=signals(h)
            return cache[key]
        # Private bindings only. A single shared tick cache requires synchronized windows.
        for name in ('_plan','_submit'):
            fn=getattr(Maker,name)
            ns=dict(fn.__globals__,signals=cached,veto=maker_gate if gate else veto)
            setattr(self,name+'_local',FunctionType(fn.__code__,ns).__get__(self))

    def _plan(self,ts):
        self._plan_local(ts)

    def _submit(self,ts):
        self._submit_local(ts)
        if self.order:
            o=self.order
            h=self.hist[o['symbol']]
            sizes=[ahead(e,o['d'],o['price']) for e in (h[-2],h[-1])]
            self.initial=self.ahead=None if None in sizes else max(sizes)
            self.printed=0.

    def _match(self,ts,e):
        o=self.order
        d,px=o['d'],o['price']
        key='sellLow' if d==1 else 'buyHigh'
        x=e.get(key)
        if executable(e) and e['funding_ts']==o['deadline'] and x and x[0]==px and math.isfinite(x[1]) and x[1]>0:
            self.printed+=x[1]
            if self.ahead is not None and self.queue:
                excess=x[1]-self.ahead
                self.ahead=max(0.,-excess)
                lot=LOT[o['symbol']]
                qty=min(o['qty'],math.floor(excess/lot+1e-9)*lot)
                if qty>0:
                    fee=qty*px*MAKER_FEE
                    self.bot.fees+=fee
                    z=features(e,d)
                    from engine import STOP,TAKE
                    self.bot.pos=dict(symbol=o['symbol'],side=o['side'],d=d,qty=qty,entry=px,ts=ts,fee=fee,
                        stop=px*(1-d*STOP),target=px*(1+d*TAKE),deadline=o['deadline'],x=z,forecast=self.bot.model.predict(z))
                    self.sample=(ts+10,o['symbol'],px,d)
                    self.filled+=1
                    self.partial+=int(qty<o['qty']-lot/2)
                    self.order=None
                    self.extra+=1
                    return e.get('bookMs',0)<=e.get(key+'Ms',ts*1000)
        if ts>=o['until'] and self.printed:
            self.details.append([ts,o['symbol'],px,self.initial,round(self.printed,8)])
        return super()._match(ts,e)

def summary(x):
    v=x.volume
    if v.halted or x.depth_test.halted:
        raise ValueError('halted')
    return [x.orders,v.blocked_orders,v.filled,v.trades,v.wins,round(v.fees+v.spread+v.slip,5),
            round(v.cash-1000,5),None if v.mark is None else round(v.mark-1000,5),x.extra,bool(v.pos)]

def run(db,start,end):
    cache={}
    bots=[Lab(q,g,cache) for g in (False,True) for q in (False,True)]
    t=start-1
    n=0
    while t<end:
        rows=db.execute('select ts,batch from ticks where ts>? and ts<=? order by ts limit 100',(t,end)).fetchall()
        if not rows or (not n and rows[0][0]!=start):
            raise ValueError('missing boundary')
        for t,raw in rows:
            group=json.loads(raw)
            if any(not {'buyHigh','sellLow','bookMs','executionReady'}<=e.keys() for e in group):
                raise ValueError('incompatible tape')
            cache.clear()
            for bot in bots:
                bot.observe(group)
            n+=1
        if n%5000==0:
            print('progress',t)
        time.sleep(.025)
    print('result',start,end,n,[summary(x) for x in bots])
    print('queues',bots[0].details[-5:])

if __name__=='__main__':
    os.nice(17)
    db=sqlite3.connect('file:/data/scalper-v1/ledger.sqlite?mode=ro',uri=True)
    db.execute('pragma query_only=ON')
    for pair in sys.argv[1:]:
        run(db,*map(int,pair.split('-')))
