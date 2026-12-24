"""Read-only, strict one-to-one pairing of closed executions on a single venue.
Feed normalized, complete executions, with partial fills already reconciled.
Amounts and costs in USDT. Funding signed as cash to account.
"""
from datetime import datetime,timezone
import math,csv,sys
FIELDS=('venue','version','symbol','side','signal_id','signal_time','window_end')
def stamp(v):
    x=datetime.fromisoformat(v)
    if x.tzinfo is None or x.astimezone(timezone.utc).year>=2027: raise ValueError('invalid time')
    return x.astimezone(timezone.utc)
def index(rows):
    out={}
    for r in rows:
        k=tuple(r[f].strip() for f in FIELDS)
        if not all(k) or k[3] not in ('long','short'): raise ValueError('invalid identity')
        s,e=map(stamp,k[-2:])
        k=k[:-2]+(s,e)
        if k in out: raise ValueError('ambiguous pair')
        fill=stamp(r['entry_time'])
        if not s<=fill<e: raise ValueError('bad window')
        vals={f:float(r[f]) for f in ('entry','amount','fees','funding','net')}
        if not all(map(math.isfinite,vals.values())) or min(vals['entry'],vals['amount'])<=0 or vals['fees']<0:
            raise ValueError('invalid amounts')
        out[k]=(fill,vals)
    return out

def compare(model,paper):
    a,b=index(model),index(paper)
    deltas=[]
    for k in sorted(a.keys()&b.keys()):
        t,x=a[k];u,y=b[k]
        direction=1 if k[3]=='long' else -1
        deltas.append(dict(signal=k[4],version=k[1],symbol=k[2],side=k[3],time=k[5].isoformat(),
            fill_delay_seconds=(u-t).total_seconds(),adverse_bp=direction*(y['entry']/x['entry']-1)*10000,
            **{f:y[f]-x[f] for f in ('fees','amount','funding','net')}))
    return dict(matched=len(deltas),only_model=len(a)-len(deltas),only_paper=len(b)-len(deltas),
                status='open' if not deltas else 'partial' if len(a)!=len(b) or len(a)!=len(deltas) else 'paired',
                deltas=deltas)

if __name__=='__main__':
    with open(sys.argv[1]) as a,open(sys.argv[2]) as b:
        print(compare(csv.DictReader(a),csv.DictReader(b)))
