"""Descriptive only. Remove each spot strategy's own five largest realized weeks."""
import csv,math,json,sys
from pathlib import Path
from weeks import weekly,top5
from portfolio120 import write
from panel205 import SYMBOLS

def run(root,controls):
    trades={}
    for s in SYMBOLS:
        with (root/f'trades_{s}205.csv').open() as f:
            for r in csv.DictReader(f):
                trades.setdefault((s,r['period'],int(r['bp'])),[]).append((int(r['exit']),float(r['pnl'])))
    for venue,period,bp,algo,rotation,*_ in controls:
        if period not in ('2022-23','2024-26'):
            continue
        for label,book in [('algo',algo),('rotation',rotation)]:
            losses={w for w,x in weekly(book).items() if x<0}
            for s in SYMBOLS:
                pnl=weekly(trades[s,period,bp])
                removed=set(top5(pnl))
                values=[pnl.get(w,0.) for w in losses-removed]
                yield dict(venue=venue,period=period,bp=bp,ref=label,symbol=s,
                    losses=len(losses),removed=len(losses&removed),
                    remaining_positive=sum(v>0 for v in values),remaining_net=math.fsum(values))

if __name__=='__main__':
    write('stress205.csv',list(run(Path('.'),json.loads(Path(sys.argv[1]).read_text()))))
