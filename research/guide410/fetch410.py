"""Public archives only. Revalidate 4h+funding inputs and retrieve entry minutes."""
import csv,sys,json,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'guide360'),str(ROOT/'guide-3586')]
from fetch360 import inputs,fetch
from replay import load


def extract(key):
    s,y,*other=key
    if other:
        bars,rates,h=load(s,y)
        assert h==other[0]
        return 'gt',s[:-4],y,bars,rates
    with open(ROOT/f'guide360/{s}.csv') as f:
        wanted={int(r['start']) for r in csv.DictReader(f) if int(r['year'])==y}
    out={}
    hashes=[]
    for m in range(1,12):
        data,h=fetch(f'monthly/klines/{s}USDT/1m/{s}USDT-1m-{y}-{m:02}')
        hashes.append(h)
        for row in csv.reader(data):
            if not row[0].isdigit():
                continue
            t=int(row[0])//1000
            if t in wanted:
                o,high,low,c,v=map(float,row[1:6])
                assert 0<low<=min(o,c)<=max(o,c)<=high and v>=0 and t not in out
                out[t]=(o,high,low,v)
    assert set(out)==wanted
    return 'pf',s,y,hashes,out


def run(key):
    for attempt in range(3):
        try:
            return extract(key)
        except Exception as e:
            if attempt==2:
                return 'error',key[0],key[1],repr(e)[:100]
            time.sleep(2**attempt)


if __name__=='__main__':
    i=int(sys.argv[1])
    jobs=[(s,y) for s in ('WLD','LINK','DOT') for y in range(2024,2027)][i::10]
    jobs+=inputs()[i::10]
    with ThreadPoolExecutor(4) as pool:
        for record in pool.map(run,jobs):
            print(json.dumps(record,separators=(',',':')),flush=True)
