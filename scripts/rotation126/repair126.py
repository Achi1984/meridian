"""Rebuild missing periods using only complete hourly UTC observations."""
from fetch126 import *
from math import fsum
from concurrent.futures import ThreadPoolExecutor

def recover(job):
    coin,t=job
    sym=WRAPPERS.get(coin,coin)+'USDT'
    url=f'{BASE}/klines/{sym}/1h/{sym}-1h-{dt(t):%Y-%m}.zip'
    dig={}
    group={}
    try:
        for r in rows(url,dig):
            at=ms(r[0])
            if at%3600000 or ms(r[6])!=at+3599999: raise ValueError(url)
            group.setdefault(at//DAY*DAY,[]).append((at,*map(float,[r[i] for i in (1,2,3,4,7)])))
    except Absent: return coin,{},{}
    result={}
    for d,g in group.items():
        if [x[0] for x in g]!=list(range(d,d+DAY,3600000)): continue
        if not all(isfinite(x) and x>0 for row in g for x in row[1:]): continue
        result[str(d)]=[g[0][1],max(x[2] for x in g),min(x[3] for x in g),g[-1][4],fsum(x[5] for x in g)]
    return coin,result,dig

if __name__=='__main__':
    archive96.download=get
    bars=json.load(open('panel/bars.json'))
    jobs=set()
    for c,a in bars.items():
        if not a: continue
        for t in range(min(map(int,a)),max(map(int,a)),DAY):
            if str(t) not in a: jobs.add((c,month(t)))
    result={}
    hashes={}
    with ThreadPoolExecutor(12) as pool:
        for c,part,dig in pool.map(recover,sorted(jobs)):
            hashes.update(dig)
            for t,v in part.items():
                if t not in bars[c]: result.setdefault(c,{})[t]=v
    print(len(jobs),len(hashes),len(result),sum(map(len,result.values())))
    Path('panel/repair.json').write_text(json.dumps(dict(bars=result,hashes=hashes)))
