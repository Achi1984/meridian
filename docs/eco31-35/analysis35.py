"""ECO31–35. Fixed diagnostic, no order, parameter tuning or signal generation."""
import json,gzip,sys
from pathlib import Path
from datetime import datetime
from decimal import Decimal as D
from collections import defaultdict
from statistics import median
import verify35
from extract35 import sha,check
BASE=Path(__file__).resolve().parents[1]
L=BASE/'l235'
PINS={'walk35.json':'26f0ec891e36932173f797538d2a6f5aaafeb0bbb97e2daa2f0b962c6f8caee9',
      'manifest.json':'77f88fbe4330f53e1657ba2c6f0a4b490013bfc543d1e1b7a0dd217d8556d770',
      'ALGO-spec.json':'5e2a7a0bf1ec9132c5c6380146a71d690ad51e6b70cfd007af207aca45e5d377',
      'WLD-spec.json':'5b2a3e654f707b6bf0af084a7a00253eb6ee1e6fdea0571e8ada6bebf744ad19',
      'ind35.json':'9173f987b16c87d8b907bdfbbe403ea49f06f4815c4db8dcd5d5991863caaba5'}
def pinned(n):
    check(sha(L/n)==PINS[n])
    return json.loads((L/n).read_text(),parse_float=D)
def stamp(s):
    t=datetime.fromisoformat(s)
    return int(t.timestamp())*1000+t.microsecond//1000

def reconstruct(segment,symbol,ref):
    p=L/segment['file']
    check(sha(p)==segment['sha256'])
    book={'asks':{},'bids':{}}
    last=0
    with gzip.open(p,'rb') as f:
        for i,line in enumerate(f,1):
            m=json.loads(line)
            t=int(m['ts'])
            check(m['instId']==symbol and last<=t and t!=ref)
            if t>ref:
                check(i==segment['lines'] and last>0 and not f.read(1))
                break
            check(m['action']==('snapshot' if i==1 else 'update'))
            last=t
            for side,levels in book.items():
                for price,qty,_ in m[side]:
                    price,qty=D(price),D(qty)
                    check(price>0 and qty>=0)
                    if qty:levels[price]=qty
                    else:levels.pop(price,None)
        else:raise ValueError('missing following update')
    bid,ask=max(book['bids']),min(book['asks'])
    check(0<bid<ask)
    return book,[bid,ask,book['bids'][bid],book['asks'][ask],last],t

def take(levels,buy,qty,ct):
    left=qty
    value=D(0)
    count=0
    for p in sorted(levels,reverse=not buy):
        if not levels[p]:continue
        n=min(levels[p],left)
        levels[p]-=n
        left-=n
        value+=p*n*ct
        count+=1
        if not left:break
    check(left==0)
    return value,count

def model():
    trades={}
    for f in (BASE/'input/v12-algo-240/events').glob('*.json'):
        for r in json.loads(f.read_text(),parse_float=D):
            if r['action']=='exit':
                trades['ALGO',r['at']]=(1,r['qty'],r['entry'],r['price'],r['funding'],r['net'],7)
    for r in json.loads((BASE/'input/wld.json').read_text(),parse_float=D)['accounts']['baseline']['ledger']:
        trades['WLD',r['entry_ms']]=(r['side'],100/r['entry_fill'],r['entry_fill'],r['exit_fill'],r['funding_paid'],r['net'],8)
    return trades

def calculate():
    coverage=verify35.run()
    manifest=pinned('manifest.json')
    segments={(m['file'].split('-L2')[0],int(t)):v for m in manifest for t,v in m['segments'].items()}
    quotes=pinned('ind35.json')
    trades=model()
    groups=defaultdict(list)
    for r in verify35.rebuild()[0]:groups[r['instrument'],stamp(r['reference_utc'])].append(r)
    check(set(groups)==set(segments) and len(quotes)==40 and len(manifest)==16)
    rows=[]
    for (symbol,ref),legs in sorted(groups.items()):
        s=symbol.split('-')[0]
        spec=pinned(s+'-spec.json')['data'][0]
        check(spec['instId']==symbol and spec['ctType']=='linear' and spec['ctValCcy']==s and spec['ctMult']=='1' and D(spec['lotSz'])==1)
        ct=D(spec['ctVal'])
        book,top,after=reconstruct(segments[symbol,ref],symbol,ref)
        check(top==quotes[symbol+'/'+str(ref)])
        bid,ask=top[:2]
        mid=(bid+ask)/2
        for r in sorted(legs,key=lambda a:a['leg']!='exit'):
            leg=r['leg']
            sign,q,opening,closing,funding,net,bp=trades[s,stamp(r['model_start'])]
            direction=sign if leg=='entry' else -sign
            price=opening if leg=='entry' else closing
            lots=int(q/ct)
            check(lots>=D(spec['minSz']))
            value,depth=take(book['asks' if direction==1 else 'bids'],direction==1,lots,ct)
            size=lots*ct
            vwap=value/size
            rows.append(dict(symbol=s,n=r['number'],leg=leg,ref=r['reference_utc'],shared=len(legs)>1,
                age_ms=ref-top[-1],next_ms=after-ref,bid=bid,ask=ask,direction=direction,lots=lots,base=size,
                value=value,vwap=vwap,impact=direction*(value-mid*size),levels=depth,mid_bp=direction*(vwap-mid)*10000/mid,
                model=price,delta_bp=direction*(vwap-price)*10000/price,fee=value*bp/10000,
                cash=-direction*value-value*bp/10000,actual=None))
    other=pinned('walk35.json')
    check(len(other)==len(rows)==44)
    for r in rows:
        key='{symbol}/{n}/{leg}'.format(**r)
        check(abs(r['value']-D(other[key]))<D('1e-8'))
    pairs=[]
    for (s,n) in sorted({(x['symbol'],x['n']) for x in rows}):
        a,b=[x for x in rows if (x['symbol'],x['n'])==(s,n)]
        check(a['leg']=='entry' and b['leg']=='exit' and a['base']==b['base'])
        r=next(r for r in groups[verify35.A if s=='ALGO' else verify35.W,stamp(a['ref'])] if r['leg']=='entry')
        sign,q,op,cl,funding,net,bp=trades[s,stamp(r['model_start'])]
        blocked=s=='WLD' and n in coverage['wld_flags']['same_bar']
        paid=funding*a['base']/q
        calc=a['cash']+b['cash']-paid
        pairs.append(dict(symbol=s,n=n,model=net,proxy=None if blocked else calc,
            stress=None if blocked else calc-a['fee']-b['fee']-max(0,paid)-a['impact']-b['impact'],
            shared=a['shared'] or b['shared'],actual=None))
    totals={}
    for s in ('ALGO','WLD'):
        z=[x for x in pairs if x['symbol']==s and x['proxy']!=None]
        v=[x for x in rows if x['symbol']==s]
        totals[s]=dict(n=len(z),model=sum(x['model'] for x in z),proxy=sum(x['proxy'] for x in z),
            stress=sum(x['stress'] for x in z),multi=sum(x['levels']>1 for x in v),
            cost_bp=median(x['mid_bp'] for x in v),worst=max(x['mid_bp'] for x in v),
            max_age=max(x['age_ms'] for x in v),min_age=min(x['age_ms'] for x in v))
    return dict(state='BLOCKED',totals=totals,legs=rows,pairs=pairs)
if __name__=='__main__':print(json.dumps(calculate(),default=str,indent=2))
