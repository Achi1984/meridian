"""Secondary paired early exits. Original stop wins before signal close."""
import csv, json, math, sys, time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'guide-3586'))
from replay import load


def exits(bars,rates,t,k):
    idx={b[0]:i for i,b in enumerate(bars)}
    i=idx[t['start']]
    j=i+k
    assert 1<=k<=6 and bars[j][0]<=t['end']
    carry=-t['side']*sum(rates.get(bars[u][0],0)*bars[u-1][4] for u in range(i+1,j+1))
    return [t['start'],bars[j][0],bars[j][1],carry]


def run(key):
    s,y=key
    for attempt in range(3):
        try:
            b,r,h=load(s,y)
            break
        except Exception:
            if attempt==2:
                raise
            time.sleep(2**attempt)
    assert h==pins[key]
    return [s,y,[exits(b,r,t,k) for t,k in requests[key]]]


if __name__=='__main__':
    pins,requests={},{}
    with open('features.csv') as f:
        backs={(x['symbol'],int(x['start'])):int(x['back']) for x in csv.DictReader(f)}
    for line in (ROOT/'guide20'/'ledger.txt').read_text().splitlines():
        if line.startswith('META'):
            s,y,*x=json.loads(line[5:])
            pins[s,y]=x[-1]
            requests[s,y]=[]
        else:
            _,s,y,t=line.split(' ',3)
            t=json.loads(t)
            if t['lane']=='trend':
                k=backs.pop((s,t['start']))
                if k and t['start']+14400*k<=t['end']:
                    requests[s,int(y)].append((t,k))
    assert not backs
    with ThreadPoolExecutor(4) as pool:
        for record in pool.map(run,sorted(requests)[int(sys.argv[1])::6]):
            print(json.dumps(record,separators=(',',':')),flush=True)
