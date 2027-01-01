"""Recover quotes and mark windows missing in daily files from monthly archives."""
from collect import read
from datetime import date
import gzip,json


def fill(old,monthly):
    return [v or w for v,w in zip(old,monthly,strict=True)]


def recover(day,coin,q,p):
    t=(date.fromisoformat(day)-date(1970,1,1)).days*86400
    def series(kind,freq,step):
        v=read(coin,kind,day[:7],freq)
        return [v.get(t+m*60) for m in range(0,721,step)]
    if not all(q):
        q=fill(q,series('klines','1h',720))
    if len(p)==13:
        daily=read(coin,'markPriceKlines',day,'1m')
        minute=fill([daily.get(t+m*60) for m in range(721)],series('markPriceKlines','1m',1))
        if all(minute):
            p=minute
        elif not all(p):
            p=fill(p,series('markPriceKlines','1h',60))
    return q,p


if __name__=='__main__':
    with open('supplement.jsonl','w') as out:
        for i in range(8):
            with gzip.open(f'legs{i}.gz','rt') as f:
                for d,c,q,p,_,_ in map(json.loads,f):
                    if len(p)==13 or not all(q):
                        a,b=recover(d,c,q,p)
                        print(d,c,len(b),all(b),all(a),flush=True)
                        if (a,b)!=(q,p):
                            print(json.dumps([d,c,a,b],separators=(',',':')),file=out)
