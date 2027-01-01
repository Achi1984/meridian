"""Build reproducible analysis inputs from the archive jobs and the WLD control."""
import csv,json,sys
from pathlib import Path
from statistics import pstdev
from contextlib import chdir
from fetch360 import COINS,ROOT
sys.path.insert(0,str(ROOT/"guide260"))
from prepare import wld
sys.path.insert(0,str(ROOT/'guide310'))
from study310 import first,events


def size(closes):
    assert len(closes)==49 and min(closes)>0
    sigma=pstdev(b/a-1 for a,b in zip(closes,closes[1:]))
    return min(100.,.5/sigma) if sigma else 100.


def rows(c,y,bars,rates,alarms):
    index={r[0]:i for i,r in enumerate(bars)}
    rates={int(t):v for t,v in rates.items()}
    for r in wld(bars,rates,y):
        t=r['start']
        i=index[t]
        closes=[b[4] for b in bars[i-49:i]]
        cut=first(r,alarms)
        px=carry=None
        if cut:
            px=bars[index[cut]][1]
            carry=-r['side']*sum(rates.get(b[0],0)*b[1] for b in bars[i+1:index[cut]+1])
        yield [c,y,t,r['end'],r['side'],r['entry'],r['exit'],r['funding'],size(closes),cut,px,carry]


def main():
    with chdir(ROOT/'guide310'):
        alarms=events()['proxy']
    features=[]
    pins={}
    samples=[]
    for i in range(10):
        with open(f'part{i}') as f:
            for k,c,y,*values in map(json.loads,f):
                if k=='gt':
                    features.extend([[c,*v] for v in values[0]])
                elif k=='lf':
                    hashes,bars,rates=values
                    pins[c+str(y)]=hashes
                    samples.extend(rows(c,y,bars,rates,alarms))
                else:
                    raise ValueError((k,c,y,values))
    assert len(features)==3439 and len(pins)==30
    prior=json.loads((ROOT/'guide260/pins.json').read_text())
    for y in range(2024,2027):
        bars,rates,hashes=json.loads((ROOT/f'guide260/part{y}').read_text())['WLD']
        assert all(prior[k]==v for k,v in hashes.items())
        samples.extend(rows('WLD',y,bars,rates,alarms))
    with open('features.csv','w',newline='') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow('coin start o h l c volume median'.split())
        writer.writerows(sorted(features))
    for coin in COINS+['WLD']:
        with open(coin+'.csv','w',newline='') as f:
            writer=csv.writer(f,lineterminator='\n')
            writer.writerow('coin year start end side entry exit funding size cut early carry'.split())
            writer.writerows(sorted(x for x in samples if x[0]==coin))
    Path('pins.json').write_text(json.dumps(pins,sort_keys=True,indent=1)+'\n')


if __name__=='__main__':
    main()
