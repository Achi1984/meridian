"""Re-use verified V12.108 windows; download only missing markets and months."""
from data108 import START, TEST, END, DATES, SKIP, market, archive96, get
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json,sys,shutil

ROOT=Path(__file__).parent

def extend(folder,out):
    archive96.download=get
    out.mkdir(exist_ok=True)
    if (folder/'manifest.json').exists():
        m=json.loads((folder/'manifest.json').read_text())
    else:
        folder.mkdir(exist_ok=True)
        if any(folder.iterdir()):
            raise ValueError('fresh folder required')
        m=dict(markets={},excluded={},start=START,test_start=TEST,end_exclusive=END)
    vol=json.loads((ROOT.parent/'lab108/ranks.json').read_text())
    cap=json.loads((ROOT/'cap50.json').read_text())
    wanted={}
    for i in range(1,25):
        key=str(DATES[i])
        for c in set(vol[key])|set(cap[key]['members']):
            if not c.isalnum() or c in SKIP:
                raise ValueError('bad coin '+c)
            wanted.setdefault(c,set()).update(range(i-1,min(25,i+2)))
    m['rankings']=vol
    m['markets']={c:v for c,v in m['markets'].items() if c in wanted}
    needs={c:months.difference(m['markets'].get(c,{}).get('months',[]))
           for c,months in wanted.items()
           if not months.issubset(m['markets'].get(c,{}).get('months',[]))}
    print('new windows',len(needs))
    with ThreadPoolExecutor(12) as pool:
        for c,item,err in pool.map(lambda c:market(folder,c,needs[c],m['markets'].get(c)),sorted(needs)):
            if item:
                m['markets'][c]=item
                shutil.copyfile(folder/(c+'.json'),out/(c+'.json'))
            if err:
                m['excluded'].setdefault(c,{}).update({str(k):v for k,v in err.items()})
    (out/'manifest.json').write_text(json.dumps(m,sort_keys=True)+'\n')

if __name__=='__main__':
    extend(Path(sys.argv[1]),Path(sys.argv[2]))
