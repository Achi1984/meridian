"""Public Binance USD-M monthly archives only."""
import csv,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'guide20'))
from markets import fetch,utc


def collect(y):
    out=[]
    pins={}
    for m in range(8 if y==2023 else 1,12 if y==2026 else 13):
        date=f'{y}-{m:02}'
        rates={}
        bars=[]
        minute={}
        for kind in ('30m','1m','fundingRate'):
            folder='fundingRate/WLDUSDT' if kind=='fundingRate' else 'klines/WLDUSDT/'+kind
            path=f'monthly/{folder}/WLDUSDT-{kind}-{date}'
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
                elif t%1800==0:
                    o,h,l,c,v=map(float,r[1:6])
                    assert 0<l<=min(o,c)<=max(o,c)<=h and v>=0
                    if kind=='30m':
                        bars.append((t,o,h,l,c))
                    else:
                        assert t not in minute
                        minute[t]=(o,h,l,v)
        end=utc(y,m+1) if m<12 else utc(y+1,1)
        assert [r[0] for r in bars]==sorted(minute)==list(range(utc(y,m),end,1800))
        for t,o,h,l,c in bars:
            a,b,d,v=minute[t]
            if not (a==o and h>=b>=d>=l):
                print("inconsistent bar",t,o,h,l,a,b,d,v,file=sys.stderr)
        times=sorted(rates)
        assert times[0]==utc(y,m) and end-times[-1]<=rates[times[-1]][0]*3600
        assert all(t-a==rates[t][0]*3600 for a,t in zip(times,times[1:]))
        out.append((bars,minute,{t:r for t,(_,r) in rates.items()}))
    return out,pins

if __name__=='__main__':
    print(json.dumps(collect(int(sys.argv[1])),separators=(',',':')))
