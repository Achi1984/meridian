"""Generate evidence requests only. No acquisition and no historical fills."""
import json,sys
from pathlib import Path
from decimal import Decimal as D
from datetime import datetime,timezone
from recorder27 import SYMBOLS,DAY,decode,check
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'end25'))

def targets():
    import matrix25
    books=matrix25.matrix()['books']
    rows=[]
    for symbol,(name,book) in zip(SYMBOLS,books.items(),strict=True):
        check(symbol.split('-')[0]==name)
        for i,r in enumerate(book['rows'],1):
            for leg in ('entry','exit'):
                t=datetime.fromisoformat(r[leg])
                check(t.year==2026 and t.month==12 and t.utcoffset().total_seconds()==0)
                rows.append(dict(instrument=symbol,number=i,leg=leg,model_start=r['start'],
                    reference_utc=r[leg],utc_date=str(t.date()),
                    reference='command' if name=='ALGO' else ('signal' if leg=='entry' else 'bar_receipt'),
                    order_arrival=None,archive_coverage='UNVERIFIED',executable_price=None))
    check(len(rows)==44)
    return rows

def assess(frames,decision,arrival,side,contracts,lot,ctval,tick,fee_bp):
    """Illustrative linear base-unit contract. No fee defaults, no imputed impact."""
    from verify30 import verify
    check(decode(frames)==verify(frames))
    check(type(decision)==type(arrival)==int and DAY<=decision<arrival<DAY+86400000)
    check(side in ('buy','sell') and all(type(x)==D and x.is_finite() and x>0 for x in
          (contracts,lot,ctval,tick)) and contracts%lot==0)
    check(type(fee_bp)==D and fee_bp.is_finite() and 0<=fee_bp<=10000)
    bids,asks={},{}
    known=before=after=None
    for frame in frames:
        event=json.loads(frame['raw'])['data'][0]
        t=int(event['ts'])
        check(t!=arrival)
        if t>arrival:
            after=t
            break
        if not (event['bids'] or event['asks']):continue
        for key,d in [('bids',bids),('asks',asks)]:
            for p,n,*_ in event[key]:
                price,size=D(p),D(n)
                check(price%tick==size%lot==0)
                if size:d[price]=size
                else:d.pop(price)
        if frame['received']<=decision:
            known=(t,(max(bids)+min(asks))/2)
        before=t
    check(known and before and after and decision-known[0]<=500 and arrival-before<=500)
    left,value=contracts,D(0)
    buying=side=='buy'
    levels=asks if buying else bids
    for p in sorted(levels,reverse=not buying):
        fill=min(left,levels[p])
        value+=p*fill*ctval
        left-=fill
        if not left:break
    base=(contracts-left)*ctval
    fee=value*fee_bp/10000
    adverse=(value-known[1]*base)*(1 if buying else -1)
    return dict(missing=left,filled_base=base,fee_filled=fee,
                full_vwap=None if left else value/base,
                synthetic_shortfall=None if left else adverse+fee,
                actual_cost=None,state='LOCKED')

if __name__=='__main__':print(json.dumps(targets(),indent=2))
