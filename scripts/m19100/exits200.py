"""Align prior ALGO candidates with the November cutoff. Only one core feed."""
import csv,sys
from pathlib import Path
from collections import defaultdict
import study165,early170,study180 as core,fade165,bridge190
from portfolio120 import write

def run(root):
    core.frozen(root)
    rows,features,prices=early170.panel(root)
    groups,_,_,_,px,audit=core.prepare(root)
    fade165.enrich(root,audit)
    recent={(r['coin'],r['entry']):r for r in audit}
    controls={}
    with Path(__file__).with_name('scores195.csv').open() as f:
        for r in csv.DictReader(f):
            if r['mode']=='algo':
                controls[r['period'],int(r['bp'])]=float(r['net'])
    dummy=defaultdict(lambda:dict(b=False,v=False,sigma=defaultdict(float)))
    output=[]
    windows=[('2022-23',0,early170.STOP)]+list(core.PERIODS)
    for period,a,b in windows:
        early=period=='2022-23'
        stream=rows if early else groups['ALGO']
        subset=[r for r in stream if a<=r[0]<r[1]<min(b,bridge190.END)]
        for bp in (7,14):
            for case in study165.CASES:
                adjusted,changes=study165.terms(subset,'ALGO',features if early else recent,
                    prices if early else px,bp,case,set())
                trades,_,n,_=core.ledger(dict(algo=adjusted),changes,bp,'algo',dummy,False)
                s=core.summarize(trades,set())
                if case=='153' and abs(s['total']-controls[period,bp])>1e-6:
                    raise ValueError('control drift')
                output.append(dict(period=period,bp=bp,rule=case,n=n,net=s['total'],
                    ex5=s['own'],dd_pct=s['dd_pct']))
    write('exits200.csv',output)

if __name__=='__main__':
    run(Path(sys.argv[1]))
