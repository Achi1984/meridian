"""Only public monthly archives. Native 4h and funding must match #3599."""
from pathlib import Path
import csv, json, math, sys, hashlib
from datetime import datetime, timezone
from statistics import median, mean
from concurrent.futures import ThreadPoolExecutor
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'guide20'))
from markets import fetch,MARKETS
H=3600


def extract(key):
    s,y=key
    bars,rates,hashes,hourly,files=[],{},[],{},{}
    for m in range(1,12 if y==2026 else 13):
        for kind,name in [(f'klines/{s}/4h','4h'),(f'fundingRate/{s}','fundingRate')]:
            data,h=fetch(f'monthly/{kind}/{s}-{name}-{y}-{m:02}')
            hashes.append(h)
            for row in csv.reader(data):
                if not row[0].isdigit():
                    continue
                t=int(row[0])//1000
                if name=='4h':
                    bars.append((t,*map(float,row[1:6])))
                else:
                    rates[t//28800*28800]=float(row[2])
    assert hashlib.sha256(''.join(hashes).encode()).hexdigest()==pins[key]
    idx={b[0]:i for i,b in enumerate(bars)}
    def hour(t):
        month=datetime.fromtimestamp(t,timezone.utc).strftime('%Y-%m')
        if month not in files:
            data,h=fetch(f'monthly/klines/{s}/1h/{s}-1h-{month}')
            files[month]=h
            for row in csv.reader(data):
                if row[0].isdigit():
                    hourly[int(row[0])//1000]=list(map(float,row[1:5]))
        return hourly[t]
    features,paths=[],[]
    for r in ledger[key]:
        start=r['start']
        if r['lane']=='flush':
            target=hour(r['event'])[0]
            for t in range(start,start+48*H,H):
                assert t%28800 or t in rates
                paths.append([s,start,t,*hour(t),rates.get(t,0),target])
        elif r['lane']=='trend':
            i=idx[start]
            assert bars[i][1]==r['entry']
            prev=bars[i-56:i-1]
            side=r['side']
            level=max(b[2] for b in prev) if side==1 else min(b[3] for b in prev)
            atr=mean(max(bars[k][2],bars[k-1][4])-min(bars[k][3],bars[k-1][4]) for k in range(i-20,i))
            assert math.isclose(2*atr,abs(r['entry']-r['stop']))
            sig=bars[i-1]
            assert side*(sig[4]-level)>0
            back=next((k+1 for k,b in enumerate(bars[i:i+6]) if side*(b[4]-level)<=0),0)
            nxt=bars[i+1][1] if i+1<len(bars) else ''
            features.append([s,start,sig[4],level,atr,sig[5],median(b[5] for b in bars[i-21:i-1]),
                             back,min(6,len(bars)-i),bars[i][4],nxt,rates.get(start+14400,0)])
    return [s,y,files,features,paths]


if __name__=='__main__':
    pins,ledger={},{}
    for line in (ROOT/'guide20'/'ledger.txt').read_text().splitlines():
        if line.startswith('META'):
            s,y,*other=json.loads(line[5:])
            pins[s,y]=other[-1]
            ledger[s,y]=[]
        else:
            _,s,y,r=line.split(' ',3)
            ledger[s,int(y)].append(json.loads(r))
    with ThreadPoolExecutor(3) as pool:
        for record in pool.map(extract,sorted(ledger)[int(sys.argv[1])::6]):
            print(json.dumps(record,separators=(',',':')),flush=True)
