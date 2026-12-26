"""Reconstruct M19.205 books for aligned windows, no tuning."""
import sys,math,csv
from pathlib import Path
import panel205 as panel
import study205
from weeks import summarize

def generate(root):
    with Path(__file__).with_name('spot205.csv').open() as f:
        ref={(r['symbol'],r['period'],int(r['bp'])):r for r in csv.DictReader(f)
             if r['atr']==r['pause']=='True'}
    books={}
    for s in panel.SYMBOLS:
        bars,opens=panel.build(root,s)
        events=list(study205.signals(bars))
        for p,a,b in study205.WINDOWS:
            for bp in (7,14):
                j,_=study205.simulate(events,opens,a,b,bp)
                trades=study205.realized(j)
                control=ref.pop((s,p,bp))
                if len(trades)!=int(control['n']) or abs(math.fsum(x for _,x in trades)-float(control['net']))>1e-6:
                    raise ValueError('trend drift')
                books[s,p,bp]=trades
    if ref:
        raise ValueError('missing trend')
    return books
