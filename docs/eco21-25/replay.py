"""ECO21/22. Only synthetic depth in integer tick-lots on 2000-01-01 and 2000-01-02.
No prices, quantities, returns or trading rules imported from the paper accounts.
"""
from fractions import Fraction
from oracle25 import verify,DAY

def require(test):
    if not test:
        raise ValueError('incomplete or contradictory execution evidence')

def probe(leg,side,qty):
    d,t=leg['decision'],leg['arrival']
    known=actual=None
    for b in leg['books']:
        if b['received']<=d: known=b
        require(b['exchange']!=t)
        if b['exchange']<t: actual=b
    require(known and actual)
    left=qty
    fills=[]
    field='asks' if side==1 else 'bids'
    for price,available in actual[field]:
        count=min(left,available)
        fills.append((price,count))
        left-=count
        if not left:break
    return dict(known=known['seq'],arrival_seq=actual['seq'],fills=fills,remaining=left,
                value=sum(p*n for p,n in fills),decision_price=known[field][0][0])

def simulate(case):
    ref=verify(case)
    q,s=case['qty'],case['side']
    for k in ('entry','exit'):
        leg=case[k]
        require(type(leg.get('available')) is int and DAY<=leg['available']<=leg['decision'])
    require(case['exit']['available']>case['entry']['arrival'])
    a=probe(case['entry'],s,q)
    b=probe(case['exit'],-s,q)
    for k,x in [('entry',a),('exit',b)]:
        require(x['known']==ref[k+'_known'] and x['value']==ref[k+'_value'])
    net=None
    if not (a['remaining'] or b['remaining']):
        fees=sum(Fraction(p*n*case['fee_bp'],10000) for leg in (a,b) for p,n in leg['fills'])
        net=s*(b['value']-a['value'])-fees+case['funding']
    require(ref['net']==net)
    return dict(entry=a,exit=b,synthetic_net=net,executable_net=None,state='LOCKED')

def fixture(symbol,side,start,end,qty=3,shift=1):
    def leg(clock,mid,sign):
        d=clock+10
        books=[]
        for i,(ex,rx,move) in enumerate([(-40,-20,0),(20,110,shift*sign),(120,130,0)],1):
            m=mid+move
            books.append(dict(symbol=symbol,seq=i,exchange=d+ex,received=d+rx,
                              bids=[[m-1,2],[m-3,4]],asks=[[m+1,2],[m+3,4]]))
        return dict(available=clock,decision=d,arrival=d+100,books=books)
    return dict(symbol=symbol,side=side,qty=qty,fee_bp=7 if symbol=='TEST_ALGO' else 8,
                funding=-1,entry=leg(start,10000,side),exit=leg(end,10000+10*side,-side))

def assess(symbol,side,entry_delay,exit_delay,span,same_bar=False):
    require(symbol in ('TEST_ALGO','TEST_WLD') and type(side) is int and side in (-1,1))
    require(all(type(v) is int and v>0 for v in (entry_delay,exit_delay,span)))
    if symbol=='TEST_ALGO':
        require(side==1 and span==14400000 and min(entry_delay,exit_delay)>=990000)
    if same_bar or entry_delay>=span:
        return 'ORDER_UNRESOLVED'
    # Relocate intervals into a fictional day. No claim about actual order latency.
    start=DAY+1000+entry_delay
    end=DAY+1000+span+exit_delay
    for delta in (-2,0,2):
        c=fixture(symbol,side,start,end,shift=delta)
        require(simulate(c)['synthetic_net'] is not None)
    return 'SYNTHETIC_ONLY'
