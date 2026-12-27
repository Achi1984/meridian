"""Generate account and isolated half-book statistics for #2935."""
import csv, math, sys
from pathlib import Path
from collections import defaultdict
from engine import MODELS, A, B, save, day
from copilot50 import without5
import risk51

class Sink:
    def writerow(self,row):
        pass


def grouped(source):
    groups=defaultdict(list)
    for row in csv.DictReader(source):
        groups[row['era'],int(row['bp'])].append(row)
    if set(groups)!={(e,b) for e in risk51.WINDOWS for b in (7,14)}:
        raise ValueError('incomplete cases')
    return groups


def isolated(rows):
    # risk51 uses 1000 initial. Double both exposure and PnL to get
    # percentage drawdown of the frozen 500 subaccount, no lot re-sizing.
    return [dict(r,size=float(r['size'])*2,pnl=float(r['pnl'])*2) for r in rows]


def record(model,era,bp,scope,rows,metrics):
    ex=without5([(day(int(r['exit'])).isoformat(),float(r['pnl'])) for r in rows])
    pnl=math.fsum(float(r['pnl']) for r in rows)
    scale=1 if scope=='pair' else .5
    if not math.isclose(metrics[6]*scale,pnl,abs_tol=1e-6):
        raise ValueError('inconsistent pnl')
    return dict(model=model,era=era,bp=bp,scope=scope,initial=1000*scale,
                sales=len(rows),entries=len(set((r['base'],r['sleeve'],r['entry']) for r in rows)),
                net=round(pnl,6),without5weeks=round(ex,6),dd15_pct=metrics[-1],
                realized_dd_pct=metrics[-2],peak_algo=round(metrics[5]*scale,6),
                cost=round(metrics[7]*scale,6),funding=round(metrics[8]*scale,6),
                missing=metrics[3],passed=pnl>0 and ex>0 and metrics[-1]<15)


def run(root,work):
    totals=[]
    parts=[]
    for model in MODELS:
        with (work/(model+'.csv')).open() as source, (work/(model+'_marks.csv')).open('w') as marks:
            groups=grouped(source)
            daily=csv.writer(marks,lineterminator='\n')
            daily.writerow('era bp date base nav'.split())
            for (era,bp),rows in sorted(groups.items()):
                m=risk51.evaluate(root,era,bp,rows,daily)
                totals.append(record(model,era,bp,'pair',rows,m))
                for base in (A,B):
                    subset=[r for r in rows if r['base']==base]
                    m=risk51.evaluate(root,era,bp,isolated(subset),Sink())
                    parts.append(record(model,era,bp,base,subset,m))
    save(work/'comparison.csv',totals)
    save(work/'sleeves.csv',parts)


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
