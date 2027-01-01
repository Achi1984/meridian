"""Post-hoc control: match retained count within UTC entry week and side."""
from collections import defaultdict
from random import Random
from math import fsum
from study import data

def matched(rows):
    groups = defaultdict(list)
    for t in rows:
        if t['state']==-1:
            groups[((t['day']+3)//7,t['side'])].append(t)
    return [([t['base'] for t in g],sum(t['dist'] for t in g)) for g in groups.values()]

if __name__=='__main__':
    rows = data()
    rng = Random(3638)
    for year in (None,2024,2025,2026):
        group = [t for t in rows if t['state']==-1 and (not year or t['year']==year)]
        cells = matched(group)
        selected = fsum(t['base'] for t in group if t['dist'])
        expected = fsum(fsum(x)*k/len(x) for x,k in cells)
        sims = sorted(fsum(v for x,k in cells for v in rng.sample(x,k)) for _ in range(2000))
        print(year or 'Gesamt',sum(k for x,k in cells),
              *(round(v,3) for v in [selected, expected,selected-expected,sims[49],sims[1949]]))
