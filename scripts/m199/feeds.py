"""Public ALGO markets only. No account services, credentials or trading endpoints."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import json
import math
from statistics import median
import time
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

M = 60_000
Q = 15*M
LOCK = int(datetime(2027,1,1,tzinfo=ZoneInfo('Europe/Vienna')).timestamp()*1000)
ID = 'ALGO-USDT-SWAP'
OKX = 'https://www.okx.com/api/v5/'
K = '?symbol=ALGOUSDT&interval=15m&limit=3'
URL = {
    'meta': OKX+'public/instruments?instType=SWAP&instId='+ID,
    'bars': OKX+'market/candles?instId='+ID+'&bar=15m&limit=102',
    'funding': OKX+'public/funding-rate-history?instId='+ID+'&limit=30',
    'book': OKX+'market/books?instId='+ID+'&sz=50',
    'perp': 'https://fapi.binance.com/fapi/v1/klines'+K,
    'spot': 'https://api.binance.com/api/v3/klines'+K,
    'oi': 'https://fapi.binance.com/futures/data/openInterestHist?symbol=ALGOUSDT&period=5m&limit=120',
}

def require(condition,reason):
    if not condition: raise ValueError(reason)

def clock():
    ms=time.time_ns()//1_000_000
    require(0<ms<LOCK,'2027 locked')
    return ms

def request(key):
    require(clock()+30_000<LOCK,'request crosses lock')
    url=URL[key]
    req=Request(url,headers={'User-Agent':'Meridian-ALGO-Paper/1.0',
                             'Accept':'application/json','Cache-Control':'no-cache'})
    try:
        with urlopen(req, timeout=12) as res:
            require(res.url==url,'unexpected redirect')
            payload=res.read(1_000_001)
    finally:
        clock()
    require(len(payload)<=1_000_000,'unexpected size')
    x=json.loads(payload)
    if url.startswith(OKX):
        require(x['code']=='0','OKX '+key)
        x=x['data']
    require(isinstance(x,list) and x,'missing '+key)
    return x

def positive(v,zero=False):
    a=float(v)
    require(math.isfinite(a) and (a>=0 if zero else a>0),'bad number')
    return a

def stamp(v):
    x=int(v)
    require(0<x<LOCK,'invalid timestamp')
    return x

def pressure(data,t):
    row,=[r for r in data if stamp(r[0])==t-Q]
    require(int(row[6])==t-1,'partial Binance candle')
    volume,buy=positive(row[5],True),positive(row[9],True)
    require(buy<=volume,'bad buy fraction')
    return buy/volume if volume else None

def market(rows,t):
    bars={}
    for r in rows:
        at=stamp(r[0])
        if at>=t:continue
        require(r[8]=='1' and at%Q==0 and at not in bars,'bad OKX candle')
        o,h,l,c=map(positive,r[1:5])
        require(l<=min(o,c)<=max(o,c)<=h,'OHLC')
        bars[at]=(o,h,c,positive(r[5],True))
    window=[bars[j] for j in range(t-97*Q,t,Q)]
    o,h,c,v=window[-1]
    raw=(h>=1.02*window[-4][0] and c<o and c<=.995*h and
         v>=1.5*median(q[3] for q in window[:-1]))
    return raw,{j+Q:bar[2] for j,bar in bars.items()}

def interest(data,t,now):
    values={}
    for x in data:
        at=stamp(x['timestamp'])
        require(x['symbol']=='ALGOUSDT' and at%(5*M)==0 and at<=now
                and at not in values,'OI grid')
        values[at]=positive(x['sumOpenInterest'])
    required=range(t-9*60*M,t,5*M)
    require(all(at in values for at in required),'missing OI')
    return {k:v for k,v in values.items() if k<=t-5*M}

def funding(data,now):
    rates={}
    for r in data:
        at=stamp(r['fundingTime'])
        rate=float(r['realizedRate'])
        require(r['instId']==ID and at<=now and at not in rates and
                math.isfinite(rate) and abs(rate)<1,'bad funding')
        rates[at]=rate
    stamps=sorted(rates)
    require(stamps[0]<=now-24*60*M and stamps[-1]>=now-8*60*M-M and
            max(b-a for a,b in zip(stamps,stamps[1:]))<=8*60*M+M,'funding gap')
    return {at:v for at,v in rates.items() if at>=now-24*60*M}

def book(instruments,quotes,now):
    meta,=instruments
    raw,=quotes
    require(meta['instId']==ID and meta['ctType']=='linear' and meta['state']=='live'
            and meta['ctValCcy']=='ALGO' and meta['settleCcy']=='USDT' and
            positive(meta['ctMult'])==1 and positive(meta['lotSz'])==1,'instrument')
    size=positive(meta['ctVal'])
    require(size==10 and positive(meta['minSz'])==1,'contract change')
    ts=stamp(raw['ts'])
    require(0<=now-ts<=10000,'stale quote')
    def side(key,sign):
        levels=[(positive(r[0]),positive(r[1])*size) for r in raw[key]]
        require(levels and all(sign*(b[0]-a[0])>0 for a,b in zip(levels,levels[1:])),'book order')
        return levels
    bids,asks=side('bids',-1),side('asks',1)
    bid,bq=bids[0]
    ask,aq=asks[0]
    require(ask>bid,'crossed book')
    return dict(bid=bid,ask=ask,bid_qty=bq,ask_qty=aq,bids=bids,asks=asks,
                ct_val=size,quote_ms=ts,spread_bps=20000*(ask-bid)/(ask+bid))

def snapshot(strict=True):
    start=clock()
    t=start//Q*Q
    errors=[]
    with ThreadPoolExecutor(6) as pool:
        jobs={key:pool.submit(request,key) for key in URL if key!='book'}
        def optional(key,parse,default):
            try:return parse(jobs[key].result())
            except Exception:
                clock()
                if strict:raise
                errors.append(key)
                return default
        raw,closes=market(jobs['bars'].result(),t)
        spot=optional('spot',lambda rows:pressure(rows,t),None)
        perp=optional('perp',lambda rows:pressure(rows,t),None)
        oi=optional('oi',lambda rows:interest(rows,t,clock()),{})
        meta=jobs['meta'].result()
        rates=jobs['funding'].result()
    quotes=request('book')
    now=clock()
    require(now//Q*Q==t and 0<=now-start<=60_000,'boundary crossed or slow')
    signal=bool(raw and spot is not None and perp is not None and spot<=.5<perp)
    return dict(now=now,t=t,signal=signal,spot=spot,perp=perp,oi=oi,
                closes=closes,funding=funding(rates,now),errors=errors,**book(meta,quotes,now))

if __name__=='__main__':
    s=snapshot()
    print(json.dumps({k:v for k,v in s.items() if not isinstance(v,(dict,list))}))
    print('OI',len(s['oi']),max(s['oi']),'Funding',s['funding'])
