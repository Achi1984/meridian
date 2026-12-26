"""M19.126. Additive phase attribution per 354 days, no missing-cell imputation."""
import math
from datetime import datetime,timezone
from pathlib import Path
import sys
from switch130 import BEGIN,RESET,END,DAY,run,write
from phase130 import phases,LABELS


def iso(t):
    return datetime.fromtimestamp(t/1000,timezone.utc).date().isoformat()


def effects(x,y):
    # x, y = share of days, trades per day in phase, mean net per trade.
    a,b,c=x
    d,e,f=y
    left=0. if c is None else a*b*c
    right=0. if f is None else d*e*f
    if c is None or f is None:
        return (0.,0.,0.,right-left)
    # Average each component's marginal contribution over all six replacement orders.
    share=(d-a)*(2*b*c+e*c+b*f+2*e*f)/6
    frequency=(e-b)*(2*a*c+d*c+a*f+2*d*f)/6
    within=(f-c)*(2*a*b+d*b+a*e+2*d*e)/6
    return share,frequency,within,0.


def analyze(books,labels):
    rows,log=[],[]
    episode={}
    for t,state in sorted(labels.items()):
        episode[t]=episode[t-DAY] if labels.get(t-DAY)==state else t
    for bp in (7,14):
        for state in LABELS:
            parts=[]
            row=dict(bp=bp,phase=state)
            for tag,period,start,end in [('early','2024-25',BEGIN,RESET),('late','2026',RESET,END)]:
                subset=[r for r in books[period,bp,'recovery'] if r['phase']==state]
                ndays=(end-start)//DAY
                days=sum(labels[t]==state for t in range(start,end,DAY))
                pnl=math.fsum(r['unit']*1000 for r in subset)
                avg=pnl/len(subset) if subset else None
                parts.append((days/ndays,len(subset)/days if days else 0.,avg))
                ids=set()
                for r in subset:
                    ep=episode[r['entry']//DAY*DAY]
                    ids.add(ep)
                    log.append(dict(period=period,bp=bp,phase=state,episode=iso(ep),
                                    entry_utc=iso(r['entry']),exit_utc=iso(r['exit']),
                                    pnl=r['pnl'],nominal1000=r['unit']*1000))
                row.update({tag+'_days':days,tag+'_n':len(subset),tag+'_episodes':len(ids),
                            tag+'_avg':avg,tag+'_normalized':pnl*354/ndays})
            impact=[v*354 for v in effects(*parts)]
            if abs(sum(impact)-(row['late_normalized']-row['early_normalized']))>1e-7:
                raise ValueError('attribution')
            row.update(zip(('phase_share','frequency','within','unsupported'),impact))
            rows.append(row)
    return rows,log


if __name__=='__main__':
    root=Path(sys.argv[1])
    rows,log=analyze(run(root)[2],phases(root))
    write('attribution130.csv',rows)
    write('recovery130.csv',log)
