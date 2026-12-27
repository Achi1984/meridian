"""Fixed operating events. Depth comparisons only, never infer fills."""
from slices45 import BASE,events,sha,check,read
import json,gzip,statistics
from decimal import Decimal as D
from analysis35 import take
import power44
L=BASE/'l245'
def load(path,pin):
    return json.loads(read(path,pin),parse_float=D)
def after_book(ref,asset,seg):
    path=L/seg['file']
    check(sha(path)==seg['sha'])
    book={'asks':{},'bids':{}}
    first=None
    last=0
    with gzip.open(path) as f:
        for i,line in enumerate(f):
            r=json.loads(line)
            t=int(r['ts'])
            check(r['instId']==asset+'-USDT-SWAP' and t>=last)
            if t>ref and first is None:first=t
            if first and t>first:
                check(t==seg['follow'] and first==seg['after'] and not f.read(1))
                break
            if r['action']=='snapshot':book={'asks':{},'bids':{}}
            else:check(i and r['action']=='update')
            for k,levels in book.items():
                for p,q,_ in r[k]:
                    p,q=D(p),D(q)
                    check(p>0 and q>=0)
                    if q:levels[p]=q
                    else:levels.pop(p,None)
            last=t
        else:raise ValueError('no successor')
    check(max(book['bids'])<min(book['asks']))
    return book,first

def compare(asset,ev,leg,ref,segment,ind=None):
    book,t=after_book(ref,asset,segment)
    bid,ask=max(book['bids']),min(book['asks'])
    side=leg['direction']
    qty=leg['lots']
    leg=dict(leg,base=D(leg['base']),value=D(leg['value']))
    cash,levels=take(book['asks' if side>0 else 'bids'],side>0,qty,leg['base']/qty)
    if ind is not None:
        check([ref,t,bid,ask,qty]==[ind[k] for k in ('touch','after','bid','ask','qty')])
        check(abs(cash-ind['value'])<D('1e-8'))
    new=cash/leg['base']
    # Positive means the later book is less favourable to the same side.
    later=asset=='WLD'
    early,late=(cash,leg['value']) if later else (leg['value'],cash)
    delta=side*(late-early)
    row=dict(n=ev['n'],leg=leg['leg'],direction=side,ref=ref,after=t,ms=t-ref,
             bid=bid,ask=ask,levels=levels,earlier_price=early/leg['base'],later_price=late/leg['base'],
             later_disadvantage=delta,actual=None)
    if later:
        row.update(receipt=ev['exit_received'],delay_ms=ev['lag_ms'],first_print=ev['stop_print'][1],
                   touch_cost_bp=side*(new/D(ev['stop_print'][1])-1)*10000)
    else:row.update(command=ev['cmd'],process_ms=ev['process_ms'])
    return row

def run():
    data=events()
    seg=load(L/'manifest.json','f433217edf29ca580fbbec32d8842f9334c7923350baaecfdc46776793ae9092')
    other=load(L/'ind42.json','e32556d91af8d1da777bfc8f059412748289054f3c72aa948a118ebd27ab99af')
    old=load(BASE/'diagnostics35.json','a4bdd7e4f1444949c32dc2593f087034ecc560743d6de752bf12471adfae87b9')
    prices={(x['symbol'],x['n'],x['leg']):x for x in old['legs']}
    out={}
    for asset,records in [('ALGO',data['algo']),('WLD',[r for r in data['wld'] if r['stop']])]:
        rows=[]
        for r in records:
            leg=prices[asset,r['n'],r.get('leg','exit')]
            ref=r['result'] if asset=='ALGO' else r['stop']
            rows.append(compare(asset,r,leg,ref,seg.pop(str(ref)),other.pop(str(r['n'])) if asset=='WLD' else None))
        deltas=[x['later_disadvantage'] for x in rows]
        out[asset]=dict(rows=rows,worse=sum(d>0 for d in deltas),better=sum(d<0 for d in deltas),
                        equal=deltas.count(0),sum=sum(deltas),median=statistics.median(deltas),state='BLOCKED')
    check(not seg and not other and len(out['ALGO']['rows'])==8 and len(out['WLD']['rows'])==11)
    listing=load(L/'catalog45.json','cc1093da3b388453e6fa59adc4759ff91feb9b3814d122f956a3c31fba2a9fcc')
    check(listing['code']=='0' and not listing['data']['details'])
    for n in ('400','5000'):
        check('NoSuchKey' in read(L/(n+'.xml'),'57f2939fd52d8ccd1540063d8f5392d52f418ffa9e59b753fa5ddf1ae6c00b1e'))
    out.update(ALGO480=dict(legs=5,required=6,actual=None,state='BLOCKED'),
               power=power44.run(),state='LOCKED')
    return out
if __name__=='__main__':print(json.dumps(run(),default=str,indent=2))
