"""Join only past volume for sizing. Follow prices are for delayed-fill diagnostics."""
import csv,sys,gzip,json,math,statistics
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'ok65'))
from source65 import paths

def prepare():
    quotes={}
    for r in paths():
        key='OKX',r['inst'].replace('-USDT-SWAP','USDT'),r['day']
        quotes[key]=[r['bars'][str(j)][4] for j in range(-60,0)]
    with (ROOT/'seven/jobs.csv').open() as f:
        expected=set(quotes)|{('Binance',c,d) for c,d,_ in csv.reader(f)}
    hashes={n:h for h,n in (s.split() for s in (ROOT/'ok60/archives.sha256').read_text().splitlines())}
    records=[]
    for i in range(4):
        with gzip.open(HERE/f'inputs{i}.gz') as f:
            for r in map(json.loads,f):
                k=r['venue'],r['coin'],r['day']
                expected.remove(k)
                vol=quotes.get(k,r['vol'])
                if k[0]=='OKX' and r['open_next'] and r['sha'] not in hashes.values():
                    raise ValueError(k)
                valid=len(vol)==60 and all(x is not None and 0<=x<math.inf for x in vol)
                records.append((k,vol,valid,r['open_next'],r['error']))
    if expected: raise ValueError('missing rows')
    records.sort()
    for name,columns,fn in [
        ('prior',['last','median','valid'],lambda v,b,x,e:[v[-1] if v else None,statistics.median(v) if b else None,int(b)]),
        ('follow',['open_next','error'],lambda v,b,x,e:[x,e])]:
        with (HERE/(name+'.csv')).open('w') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(['venue','coin','day',*columns])
            for k,*a in records: w.writerow([*k,*fn(*a)])
    for i in range(0,len(records),40):
        with (HERE/f'volume{i//40}.jsonl').open('w') as f:
            for k,v,*_ in records[i:i+40]:
                print(json.dumps([*k,v],separators=(',',':'),allow_nan=False),file=f)

if __name__=='__main__': prepare()
