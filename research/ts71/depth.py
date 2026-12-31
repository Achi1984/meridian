"""TS74. Additional depth diagnostic, one snapshot per signal, no execution."""
from capture import get,now,assess,D
import sys,json
from concurrent.futures import ThreadPoolExecutor

def walk(x,side,stake):
    a=assess(x,side,stake)
    if a['state']!='snapshot':
        return a
    need=D(a['contracts'])
    unit=D(x['spec']['ctVal'])
    if need<D(x['spec']['minSz']):
        return dict(a,depth='below_minimum')
    rows=x['book']['asks' if side=='buy' else 'bids']
    sign=1 if side=='buy' else -1
    cost=D(0)
    left=need
    prev=None
    for i,level in enumerate(rows,1):
        p,q=map(D,level[:2])
        if (not p.is_finite() or not q.is_finite() or min(p,q)<=0 or
            (prev is not None and sign*(p-prev)<=0) or p%D(x['spec']['tickSz']) or q%D(x['spec']['lotSz'])):
            raise ValueError('bad depth')
        prev=p
        amount=min(left,q)
        cost+=amount*p
        left-=amount
        if not left:
            avg=cost/need
            return dict(a,depth='visible',levels=i,vwap=float(avg),value=float(cost*unit),
                        within_stake=cost*unit<=D(str(stake)),impact_bp=float(sign*10000*(avg/D(a['price'])-1)))
    return dict(a,depth='insufficient',missing_contracts=str(left))

def spec(inst):
    return {k:v for k,v in get('public/instruments?instType=SWAP&instId='+inst).items()
            if k in ('instId','state','ctType','ctValCcy','ctVal','ctMult','minSz','lotSz','tickSz')}

def collect(inst,metadata,signal=None):
    out=dict(instrument=inst,spec=metadata,started=now(),signal=signal)
    out['request']=now()
    out['book']=get('market/books?instId='+inst+'&sz=20')
    out['received']=now()
    return out

def stream(lines,metadata):
    seen=set()
    for line in lines:
        try:
            event=json.loads(line)
            if event['id'] in seen:
                raise ValueError('duplicate')
            seen.add(event['id'])
            inst=event['instrument']
            x=collect(inst,metadata[inst],event)
            yield dict(raw=x,assessment=walk(x,event['side'],event['stake']))
        except Exception as e:
            yield dict(gap=type(e).__name__,input=line.strip())

if __name__=='__main__':
    instruments=['ALGO-USDT-SWAP','WLD-USDT-SWAP']
    with ThreadPoolExecutor(2) as pool:
        metadata=dict(zip(instruments,pool.map(spec,instruments)))
        if sys.argv[1:]==['--stream']:
            for row in stream(sys.stdin,metadata):
                print(json.dumps(row),flush=True)
        else:
            print(json.dumps(list(pool.map(collect,instruments,metadata.values())),indent=1))
