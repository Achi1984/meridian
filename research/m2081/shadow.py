"""Descriptive attribution using original sizes, not a resimulation."""
from collections import defaultdict
from pathlib import Path
import math,sys,csv
from engine import save
from trades81 import rounded


def attribution(path):
    groups=defaultdict(list)
    with path.open() as f:
        for x in csv.DictReader(f):
            if x['leg']=='long':
                groups[x['era'],int(x['bp']),x['passed']].append(x)
    for (era,bp,passed),g in sorted(groups.items()):
        w=sum(float(x['net'])>0 for x in g)
        yield dict(era=era,bp=bp,decision='keep' if passed=='True' else 'skip',
                   entries=len(g),wins=w,win_pct=100*w/len(g),
                   net=math.fsum(float(x['net']) for x in g),
                   cost=math.fsum(float(x['cost']) for x in g),
                   funding=math.fsum(float(x['funding']) for x in g))


if __name__=='__main__':
    save(Path(sys.argv[2]),rounded(attribution(Path(sys.argv[1]))))
