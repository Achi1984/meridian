"""Generate frozen descriptive attribution, no selection."""
from pathlib import Path
from collections import defaultdict
from datetime import date,timedelta
from math import fsum
import csv,sys
import replay46 as r
from claude46 import weights
from copilot50 import without5
from portfolio import stress


def attribute(rows,labels,clock):
    by=defaultdict(list)
    for row in rows:
        phase=labels[r.day(row[clock])]['phase']
        by[row['base'],phase].append(row['pnl'])
    return by


def summary(rows):
    by=defaultdict(list)
    for x in rows:
        by[r.day(x['exit']).isocalendar()[:2]].append(x['pnl'])
    return fsum(x['pnl'] for x in rows),stress([fsum(v) for v in by.values()])


def check(inputs,prices,folder,out):
    books,maps=r.run(inputs,prices,folder,out)
    with open(prices) as f:
        btc={date.fromisoformat(d):float(c) for d,c in csv.reader(f)}
    results,detail=[],[]
    for era,(a,b) in r.PERIODS.items():
        labels=maps[era]
        days=[a+timedelta(days=i) for i in range(-200,(b-a).days)]
        expected=weights([btc[d] for d in days])
        if expected!=[v['weight'] for v in labels.values()]:
            raise ValueError('Claude reference')
        for bp in (7,14):
            for name,journal in books.items():
                rows=[x for x in journal if x['era']==era and x['bp']==bp]
                net,ex=summary(rows)
                ref=without5([(r.day(x["exit"]).isoformat(),x["pnl"]) for x in rows])
                if abs(ref-ex)>1e-7:
                    raise ValueError("Copilot reference")
                results.append(dict(era=era,bp=bp,model=name,n=len(rows),net=round(net,6),without5weeks=round(ex,6)))
                for clock in ('entry','exit'):
                    groups=attribute(rows,labels,clock)
                    for (book,phase),pnl in sorted(groups.items()):
                        detail.append(dict(era=era,bp=bp,model=name,clock=clock,book=book,phase=phase,
                                           n=len(pnl),net=round(fsum(pnl),6)))
    r.save(Path(out)/'results.csv',results)
    r.save(Path(out)/'phases.csv',detail)
    print(sum(map(len,maps.values())),'daily weights checked')


if __name__=='__main__':
    check(*sys.argv[1:])
