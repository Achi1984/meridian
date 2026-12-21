"""Re-rank the original archived snapshot after tightening class exclusions."""
from data108 import DATES, SKIP, market, rank, archive96, get
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import sys


def refresh(folder):
    archive96.download=get
    source=json.loads((folder/'ranking-inputs.json').read_text())
    m=json.loads((folder/'manifest.json').read_text())
    vol={c:{int(k):v for k,v in x.items()} for c,x in source['volumes'].items() if c not in SKIP}
    wanted={}
    for i in range(1,25):
        key=str(DATES[i])
        ranked=rank(vol,i)
        if len(ranked)!=100 or SKIP.intersection(ranked):
            raise ValueError('bad selection')
        for c in ranked:
            wanted.setdefault(c,set()).update(range(i-1,min(25,i+2)))
        m['rankings'][key]=ranked
    for c in set(m['markets'])-set(wanted)-set(m['candidates']):
        del m['markets'][c]
        m['excluded'].pop(c,None)
    needs={c:months.difference(m['markets'].get(c,{}).get('months',[]))
           for c,months in wanted.items()
           if not months.issubset(m['markets'].get(c,{}).get('months',[]))}
    print('Updated market windows',len(needs))
    with ThreadPoolExecutor(12) as pool:
        for c,item,err in pool.map(lambda c:market(folder,c,needs[c],m['markets'].get(c)),sorted(needs)):
            if not item:
                raise ValueError('no data '+c)
            m['markets'][c]=item
            if err:
                m['excluded'].setdefault(c,{}).update({str(k):v for k,v in err.items()})
    m['universe_size']=len(vol)
    (folder/'manifest.json').write_text(json.dumps(m,sort_keys=True,indent=2)+'\n')
    Path('results').mkdir(exist_ok=True)
    Path('results/ranks.json').write_text(json.dumps(m['rankings'],sort_keys=True,indent=1)+'\n')


if __name__=='__main__':
    refresh(Path(sys.argv[1]))
