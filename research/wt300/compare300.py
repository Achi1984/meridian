"""Partial identification over possible extra triggers in missing hours."""
from joint import ratios
import csv,json,sys
from collections import Counter
from datetime import datetime,timezone
from math import prod
from inputs300 import START,END,ORIGIN,Path,BAR,stamp,DAY
from archive300 import H
from models import ARMS,COSTS,cast,candidate,eligible
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'wt240'))
from validate import signals,clock,cascade

def utc(t):
    return datetime.fromtimestamp(t/1000,timezone.utc).isoformat()

def write(name,rows):
    with open(name,'w',newline='') as f:
        out=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n')
        out.writeheader()
        out.writerows(rows)

def collect(data):
    all_rows=[]
    coverage=[]
    counts=Counter()
    control={}
    for m in range(6,10):
        source=json.loads(Path(f'hours{m}.json').read_text())
        start=stamp(2026,m)
        seen=Counter()
        for hour in range((stamp(2026,m+1)-start)//H):
            ts=start+hour*H
            sha,records=source.get(str(hour),(None,'absent'))
            error='' if sha else str(records)
            pairs=[]
            if sha:
                assert len(sha)==64
                for t,e,rx,d in records:
                    if not ts<=rx<ts+H or d not in (-1,1):raise ValueError('bad clock')
                    if clock(t,rx):
                        pairs.append((t,rx,d))
                        if hour<24:seen[t//1000,d]+=1
                counts['hours']+=1
                counts['messages']+=len(records)
                counts['same_bar']+=len(pairs)
            else:counts['missing']+=1
            groups=signals(pairs,ORIGIN)
            coverage.append(dict(utc=utc(ts),sha256=sha,events=len(records) if sha else None,
                                 usable=len(pairs) if sha else None,error=error))
            for k in range((ts-ORIGIN)//BAR,(ts-ORIGIN)//BAR+4):
                if sha:
                    d=cascade(groups.get(k,()))
                    if not d:continue
                    counts['burst']+=1
                    primary,btc=eligible(data,k,d)
                    if primary:counts['primary']+=1
                    if not primary or not btc:continue
                    counts['confirmed']+=1
                else:
                    possibilities=[s for s in (-1,1) if all(eligible(data,k,s))]
                    if not possibilities:continue
                    d,=possibilities
                    counts['possible']+=1
                all_rows.append(candidate(data,k,d,not sha))
        truth=Counter(map(tuple,data['ref'][str(m)]))
        control[m]=[sum(truth.values()),sum(seen.values()),sum((truth&seen).values())]
    assert len(coverage)==2928 and all(a['j']<b['j'] for a,b in zip(all_rows,all_rows[1:]))
    return all_rows,coverage,dict(counts),control

def merge(state,key,low,high):
    if key in state:
        prev,next_=state[key]
        low=[min(a,b) for a,b in zip(low,prev)]
        high=[max(a,b) for a,b in zip(high,next_)]
    state[key]=(low,high)

def span(rows,arm,month=None):
    # Identical last occupied bars have identical feasible continuations.
    # Each metric's extremes are propagated independently.
    labels=['end','double','triple','trades','wins','locked','armed']
    initial=[150.]*3+[0]*4
    state={-1:(initial,initial)}
    for row in rows:
        t=row['j']
        x=row[arm]
        use=month is None or stamp(2026,month)<=ORIGIN+(t-2)*BAR<stamp(2026,month+1)
        def advance(v):
            if not use:return v
            factors=[1+r for r in x['net']]
            assert min(factors)>0
            return [a*b for a,b in zip(v,factors)]+[v[3]+1,v[4]+int(x['net'][0]>0),
                 v[5]+int(x['status']=='lock'),v[6]+int(x['armed'])]
        nxt={}
        for busy,(lo,hi) in state.items():
            if busy>=t or row['optional']:merge(nxt,busy,lo,hi)
            if busy<t:merge(nxt,x['last'],advance(lo),advance(hi))
        state=nxt
    return {name:[min(z[0][i] for z in state.values()),max(z[1][i] for z in state.values())]
            for i,name in enumerate(labels)}

def pairs(rows,other):
    # All entries accepted by the baseline. Alternative exits do not block
    # later paired trials. Sums of individual deltas are not portfolio returns.
    state={(-1,0):([0]*6,[0]*6)}
    for row in rows:
        base,x=row['follow'],row[other]
        delta=[a-b for a,b in zip(x['net'],base['net'])]+[
            int(x['net'][0]>base['net'][0]+1e-12),int(x['net'][0]<base['net'][0]-1e-12),
            int(x['status']=='lock' and base['status']=='tp')]
        nxt={}
        for (busy,n),(lo,hi) in state.items():
            if busy>=row['j'] or row['optional']:merge(nxt,(busy,n),lo,hi)
            if busy<row['j']:
                merge(nxt,(base['last'],n+1),[a+b for a,b in zip(lo,delta)],[a+b for a,b in zip(hi,delta)])
        state=nxt
    out={}
    for i,name in enumerate(['avg_bp','avg_bp_double','avg_bp_triple','better','worse','capped_tp']):
        vals=[bounds[i]*(10000/n if i<3 else 1) for (_,n),v in state.items() if n for bounds in v]
        out[name]=[min(vals),max(vals)] if vals else None
    return out

def main():
    data=cast(json.loads(Path('context.json').read_text()))
    rows,coverage,counts,control=collect(data)
    report=calculate(rows,counts,control)
    save(rows,coverage,report,data)
    print(report)

def calculate(rows,counts,control):
    report=dict(counts=counts,control=control,
        relative={a:ratios(rows,a,"follow") for a in ARMS[1:]},
        combined={a:span(rows,a) for a in ARMS},
        monthly={m:{a:span(rows,a,m) for a in ARMS} for m in range(6,10)},
        paired={a:pairs(rows,a) for a in ARMS[1:]})
    return report

def save(rows,coverage,report,data):
    write('coverage.csv',coverage)
    ledger=[]
    for row in rows:
        t=row['j']
        for arm in ARMS:
            x=row[arm]
            ledger.append(dict(entry=utc(ORIGIN+t*BAR),optional=int(row['optional']),arm=arm,
                direction=x['side'],exit_bar=utc(ORIGIN+x['last']*BAR),status=x['status'],armed=int(x['armed']),
                net=x['net'][0],double=x['net'][1],triple=x['net'][2]))
    write('opportunities.csv',ledger)
    for name,obj in [('results',report),('sources',data['files'])]:
        Path(name+'.json').write_text(json.dumps(obj,indent=2)+'\n')
if __name__=='__main__':main()
