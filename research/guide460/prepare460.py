"""Rebuild BTC pairs and entry contexts from hash-checked predecessor archives."""
import csv,json
from pathlib import Path
from statistics import pstdev
from datetime import datetime,timezone

ROOT=Path(__file__).resolve().parents[1]

def read(path):
    with open(path) as f:
        return list(csv.DictReader(f))

def save(name,header,rows):
    with open(name+'.csv','w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(header.split())
        w.writerows(rows)

def phases():
    btc={}
    pins=json.loads((ROOT/'guide210/coverage.json').read_text())
    for i in range(5):
        with open(ROOT/f'guide210/part{i}') as f:
            for c,y,data,*_ in map(json.loads,f):
                if c=='BTC':
                    assert [h for h,_ in data]==pins[str(y)]
                    for _,bars in data:
                        btc.update(bars)
    starts={int(r['start']) for r in read(ROOT/'guide410/trend.csv') if r['replay']=='1' and r['base']=='0'}
    save('btc','start prior current',[(t,btc.get(t-43*14400),btc.get(t-14400)) for t in sorted(starts)])

def contexts():
    pins=json.loads((ROOT/'guide260/pins.json').read_text())
    entries=read(ROOT/'guide260/entries.csv')
    rows=[]
    hashes={}
    for y in range(2024,2027):
        quotes,h=json.loads(Path(f'part{y}').read_text())
        hashes.update(h)
        data=json.loads((ROOT/f'guide260/part{y}').read_text())
        for coin in ('ALGO','WLD'):
            bars,_,h=data[coin]
            assert all(pins[k]==v for k,v in h.items())
            indices={b[0]:i for i,b in enumerate(bars)}
            use={int(r['start']):float(r['entry']) for r in entries
                 if (r['name']=='WLD')==(coin=='WLD') and datetime.fromtimestamp(int(r['start']),timezone.utc).year==y}
            if coin=='ALGO':
                assert set(map(int,quotes))==set(use)
            for t,e in sorted(use.items()):
                i=indices[t]
                closes=[b[4] for b in bars[i-49:i]]
                returns=[b/a-1 for a,b in zip(closes,closes[1:])]
                assert len(returns)==48 and bars[i][1]==e
                q=quotes[str(t)] if coin=='ALGO' else []
                if q:
                    assert q[0]==e and bars[i][3]<=q[2]<=e<=q[1]<=bars[i][2]
                rows.append([coin,t,closes[-1],pstdev(returns),pstdev(returns[:24]),pstdev(returns[24:]),*q,
                             *([] if q else ['']*4)])
    save('context','coin start prior sigma old new o h l v',rows)
    Path('pins.json').write_text(json.dumps(hashes,indent=1,sort_keys=True)+'\n')

if __name__=='__main__':
    phases()
    contexts()
