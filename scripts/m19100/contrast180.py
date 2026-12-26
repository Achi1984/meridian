"""Descriptive decomposition only, on equal-notional trade returns."""
from pathlib import Path
import csv
from statistics import mean
import math
from history import guard
from portfolio120 import write


def contrast(rows):
    result=[]
    for year in ('2024','2025'):
        samples=[[r for r in rows if r['period']==y] for y in (year,'2026')]
        if any(set(r['phase'] for r in sample)!={'bull','sideways'} for sample in samples):
            raise ValueError('unsupported group')
        for phase in ('bull','sideways'):
            groups=[[r['net']/r['size']*100 for r in sample if r['phase']==phase] for sample in samples]
            a,b=[len(g)/len(s) for g,s in zip(groups,samples)]
            x,y=map(mean,groups)
            result.append(dict(start=year,end='2026',phase=phase,start_weight=a,end_weight=b,
                start_pct=x,end_pct=y,mix_pp=(b-a)*(x+y)/2,within_pp=(y-x)*(a+b)/2))
        old,new=[mean(100*r['net']/r['size'] for r in sample) for sample in samples]
        if abs(new-old-math.fsum(r['mix_pp']+r['within_pp'] for r in result[-2:]))>1e-10:
            raise ValueError('unexplained difference')
    return result


if __name__=='__main__':
    guard()
    trades=list(csv.DictReader(Path('trades180.csv').read_text().splitlines()))
    for r in trades:
        guard(int(r['exit']))
        r.update(net=float(r['net']),size=float(r['size']))
    write('contrast180.csv',contrast(trades))
