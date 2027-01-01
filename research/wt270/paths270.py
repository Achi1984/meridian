"""Independent forward enumeration of actual occupancy paths, no equity pruning."""
from itertools import product
from math import prod,isclose
import csv,json
from pathlib import Path
from oracles.hold270_ref import choose
from review270 import utc
DAY=86400000
BAR=900000

def enumerate_paths(rows):
    paths=[[]]
    for i,r in enumerate(rows):
        new=[]
        for path in paths:
            busy=bool(path) and rows[path[-1]]['exit']>=r['t']
            if busy or r['optional']:new.append(path)
            if not busy:new.append(path+[i])
        paths=new
    for path in paths:
        indices=[i for i,r in enumerate(rows) if not r['optional'] or i in path]
        picked=choose([(rows[i]['t'],rows[i]['exit']) for i in indices])
        assert path==[indices[j] for j in picked]
    return paths

def metrics(rows):
    values=[150]
    for r in rows:values.append(values[-1]*(1+r['r']))
    dd=max(1-v/max(values[:i+1]) for i,v in enumerate(values))
    return dict(trades=len(rows),wins=sum(r['r']>0 for r in rows),
                end=values[-1],double=150*prod(1+r['z'] for r in rows),
                triple=150*prod(1+2*r['z']-r['r'] for r in rows),dd_pct=dd*100)

def verify():
    with open('bounds_inputs.csv') as f:
        rows=[{k:(float(v) if k in ('r','z') else int(v)) for k,v in x.items()} for x in csv.DictReader(f)]
    paths=enumerate_paths(rows)
    result={'paths':len(paths),'reachable_unknown_entries':[utc(r['t']) for i,r in enumerate(rows)
                      if r['optional'] and any(i in path for path in paths)]}
    for month in ['combined','2026-10','2026-11']:
        runs=[metrics([rows[i] for i in path if month=='combined' or utc(rows[i]['t']).startswith(month)]) for path in paths]
        result[month]={k:[min(v[k] for v in runs),max(v[k] for v in runs)] for k in runs[0]}
    limits=json.loads(Path('bounds.json').read_text())['combined']['limits']
    for k,expected in zip(['end','double','triple'],limits):
        assert all(isclose(a,b,abs_tol=1e-10) for a,b in zip(result['combined'][k],expected))
    print(result)
    Path('paths.json').write_text(json.dumps(result,indent=2)+'\n')

if __name__=='__main__':verify()
