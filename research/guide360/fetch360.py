"""One-off verification of public archive inputs. No account data."""
import csv,hashlib,json,sys,math
from pathlib import Path
from statistics import median
from concurrent.futures import ThreadPoolExecutor
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'guide260'))
from fetch260 import fetch,utc
COINS='ETH SOL BNB XRP ADA DOGE AVAX LINK DOT LTC'.split()


def inputs():
    pins={}
    starts={}
    for line in (ROOT/'guide20/ledger.txt').read_text().splitlines():
        if line.startswith('META'):
            s,y,*other=json.loads(line[5:])
            pins[s,y]=other[-1]
            starts[s,y]=[]
        else:
            _,s,y,t=line.split(' ',3)
            r=json.loads(t)
            if r['lane']=='trend':
                starts[s,int(y)].append(r['start'])
    coverage=json.loads((ROOT/'guide210/coverage.json').read_text())
    with open(ROOT/'guide210/trend.csv') as f:
        for r in csv.DictReader(f):
            k=(r['coin']+'USDT',int(r['year']))
            pins[k]=coverage[r['coin']+r['year']]
            starts.setdefault(k,[]).append(int(r['start']))
    return [(s,y,h,starts[s,y]) for (s,y),h in sorted(pins.items())]


def extract(job):
    s,y,*info=job
    trend=bool(info)
    kind='4h' if trend else '30m'
    begin=1 if trend else 0
    end=13 if trend and y!=2026 else 12
    hashes=[]
    bars=[]
    rates={}
    for m in range(begin,end):
        d=f'{y}-{m:02}' if m else f'{y-1}-12'
        for typ in ([kind,'fundingRate'] if m else [kind]):
            folder=f'klines/{s}/{typ}' if typ==kind else f'fundingRate/{s}'
            data,h=fetch(f'monthly/{folder}/{s}-{typ}-{d}')
            hashes.append(h)
            if trend and typ!=kind:
                continue
            for row in csv.reader(data):
                if not row[0].isdigit():
                    continue
                ms=int(row[0])
                t=ms//1000
                if typ==kind:
                    o,h,l,c,v=map(float,row[1:6])
                    assert 0<l<=min(o,c)<=max(o,c)<=h and v>=0 and math.isfinite(h+v)
                    bars.append((t,o,h,l,c,v))
                else:
                    t=t//3600*3600
                    assert ms-t*1000<=60000 and t not in rates and abs(float(row[2]))<1
                    rates[t]=(int(row[1]),float(row[2]))
    stop=utc(y+1) if end==13 else utc(y,12)
    start=utc(y) if trend else utc(y-1,12)
    assert [b[0] for b in bars]==list(range(start,stop,14400 if trend else 1800))
    if trend:
        digest,starts=info
        assert hashlib.sha256(''.join(hashes).encode()).hexdigest()==digest
        feats=[]
        for t in starts:
            i=(t-start)//14400
            assert i>=56 and bars[i-1][0]+14400==t
            feats.append([t,*bars[i-1][1:],median(b[5] for b in bars[i-21:i-1])])
        return ['gt',s[:-4],y,feats]
    ts=sorted(rates)
    assert ts[0]==utc(y) and stop-ts[-1]<=rates[ts[-1]][0]*3600
    assert all(t-a==rates[t][0]*3600 for a,t in zip(ts,ts[1:]))
    return ['lf',s[:-4],y,hashes,bars,{t:x for t,(_,x) in rates.items()}]


def run(job):
    try:
        return extract(job)
    except Exception as e:
        return ['error',job[0],job[1],repr(e)[:100]]


if __name__=='__main__':
    i=int(sys.argv[1])
    jobs=inputs()[i::10]+[(COINS[i]+'USDT',y) for y in range(2024,2027)]
    with ThreadPoolExecutor(4) as pool:
        for record in pool.map(run,jobs):
            print(json.dumps(record,separators=(',',':')),flush=True)
