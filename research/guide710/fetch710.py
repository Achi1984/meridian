"""Public Binance USD-M monthly archives only."""
import csv,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'guide20'))
from markets import fetch,utc


def collect(y):
    out=[]
    pins={}
    for m in (range(8,13) if y==2023 else (11,12)):
        date=f'{y}-{m:02}'
        rates={}
        bars=[]
        minute={}
        for kind in ('30m','1m','fundingRate'):
            folder='fundingRate/SOLUSDT' if kind=='fundingRate' else 'klines/SOLUSDT/'+kind
            path=f'monthly/{folder}/SOLUSDT-{kind}-{date}'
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

import urllib.request,urllib.parse,time

def okx(symbol,start,end,bar=None):
    rows={}
    cursor=end*1000
    step=1800 if bar=='30m' else 14400
    route='market/history-candles' if bar else 'public/funding-rate-history'
    while cursor>start*1000:
        args=dict(instId=symbol+'-USDT-SWAP',after=cursor,limit=100)
        if bar:
            args['bar']=bar
        url='https://www.okx.com/api/v5/'+route+'?'+urllib.parse.urlencode(args)
        for retry in range(3):
            try:
                time.sleep(.25)
                with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Meridian-paper/1'}),timeout=20) as response:
                    packet=json.load(response)
                assert packet['code']=='0' and packet['data'], (symbol,route,cursor,packet.get('msg'))
                break
            except Exception:
                if retry==2:
                    raise
                time.sleep(2**retry)
        old=cursor
        for r in packet['data']:
            ms=int(r[0] if bar else r['fundingTime'])
            cursor=min(cursor,ms)
            if ms<start*1000:
                continue
            t=ms//1000
            assert ms==t*1000 and ms<old and t not in rows
            if bar:
                assert r[8]=='1'
                o,h,l,c=map(float,r[1:5])
                assert 0<l<=min(o,c)<=max(o,c)<=h
                rows[t]=[t,o,h,l,c]
            else:
                rate=float(r['realizedRate'])
                assert abs(rate)<1 and t%1800==0 and r['instId']==args['instId']
                rows[t]=rate
        assert cursor<old
    if bar:
        assert sorted(rows)==list(range(start,end,step))
    else:
        assert all(t in rows for t in range(start,end,28800))
    return rows

if __name__=='__main__':
    i=int(sys.argv[1])
    if i<3:
        record=collect(2023+i)
    else:
        c=('WLD','SOL')[i-3]
        a=utc(2026,10)+12*86400
        b=utc(2026,12)+30*86400
        record=[okx(c,a,b,'30m'),okx(c,a,b),okx('BTC',utc(2026,11)+22*86400,b,'4H')]
    print(json.dumps(record,separators=(',',':'),sort_keys=True))
