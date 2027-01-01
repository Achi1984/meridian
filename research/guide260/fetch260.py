"""Public Binance USD-M archives for offline replay only."""
import csv,sys,json,math
from datetime import datetime,timezone
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'guide20'))
from markets import fetch,utc


def collect(s,y):
    bars=[]
    rates={}
    pins={}
    for m in range(-1 if s=='BTC' else 0,12):
        date=f'{y-(m<=0)}-{(m-1)%12+1:02}'
        for kind in (['fundingRate'] if s!='BTC' and m>0 else [])+['5m' if s=='BTC' else ('15m' if s=='ALGO' else '30m')]:
            coin=s+'USDT'
            folder=f'fundingRate/{coin}' if kind=='fundingRate' else f'klines/{coin}/{kind}'
            path=f'monthly/{folder}/{coin}-{kind}-{date}'
            data,pins[path]=fetch(path)
            for r in csv.reader(data):
                if not r[0].isdigit():
                    continue
                ms=int(r[0])
                t=ms//1000
                if kind=='fundingRate':
                    t=t//3600*3600
                    assert ms-t*1000<=60000 and t not in rates and abs(float(r[2]))<1
                    rates[t]=(int(r[1]),float(r[2]))
                elif s=='BTC':
                    if t%86400==0:
                        bars.append((t,float(r[1])))
                else:
                    o,h,l,c,v=map(float,r[1:6])
                    assert 0<l<=min(o,c)<=max(o,c)<=h and v>=0 and math.isfinite(h+v)
                    bars.append((t,o,h,l,c,v))
    step={'BTC':86400,'ALGO':900,'WLD':1800}[s]
    end=utc(y,12)
    assert [b[0] for b in bars]==list(range(utc(y-1,11 if s=='BTC' else 12),end,step))
    if rates:
        times=sorted(rates)
        assert times[0]==utc(y) and end-times[-1]<=rates[times[-1]][0]*3600
        assert all(t-a==rates[t][0]*3600 for a,t in zip(times,times[1:]))
    elif s!='BTC':
        raise ValueError('missing funding')
    return bars,{t:r for t,(_,r) in rates.items()},pins


if __name__=='__main__':
    y=int(sys.argv[1])
    print(json.dumps({s:collect(s,y) for s in ('BTC','ALGO','WLD')},separators=(',',':')))
