"""Public point-in-time CMC baskets, Binance USD-M daily bars and funding."""
from pathlib import Path
import json,time
from concurrent.futures import ThreadPoolExecutor
from math import isfinite
import cap114
from data108 import get,Absent,archive96,BASE,WRAPPERS,ms,rows,stamp,DAY
from bar120 import month,dt,next_month
from urllib.request import urlopen,Request

START,END=stamp(2021,12),stamp(2026,12)
CORE='BTC ETH XRP ADA LINK LTC BCH DOT BNB DOGE SOL UNI AVAX'.split()

def dominance(table):
    basket=sorted((r for r in table['rows'] if r[4] and r[4]>0),key=lambda r:-r[4])[:100]
    if len(basket)!=100 or basket[0][1]!='BTC': raise ValueError('bad dominance sample')
    return round(100*basket[0][4]/sum(r[4] for r in basket),4)

def cap(t):
    for attempt in range(4):
        try:
            table=cap114.fetch(t)
            old=cap114.DATES
            try:
                cap114.DATES=[0,t]
                record=cap114.select({str(t):table})[t]
            finally: cap114.DATES=old
            record['dom100']=dominance(table)
            return record
        except Exception as e:
            print(t,str(e)[:90])
            if attempt==3: raise
            time.sleep(2**attempt)

def batch(task):
    coin,t,kind=task
    sym=WRAPPERS.get(coin,coin)+'USDT'
    folder=f'fundingRate/{sym}' if kind=='fundingRate' else f'klines/{sym}/1d'
    url=f'{BASE}/{folder}/{sym}-{kind}-{dt(t):%Y-%m}.zip'
    dig={}
    data={}
    try:
        for r in rows(url,dig):
            if kind=='1d':
                at=ms(r[0])
                v=[float(r[j]) for j in (1,2,3,4,7)]
                if not all(isfinite(x) and x>0 for x in v): continue
                if at%DAY or ms(r[6])!=at+DAY-1 or not v[2]<=min(v[0],v[3])<=max(v[0],v[3])<=v[1]: raise ValueError(url)
            else:
                at,h,rate=archive96.funding(r)
                v=[h,rate]
            if at in data: raise ValueError(url)
            data[at]=v
    except Absent: return task,{},{},'absent'
    except Exception as e: return task,{},{},str(e)[:120]
    return task,data,dig,None

def fetch():
    out=Path('panel')
    out.mkdir(exist_ok=True)
    archive96.download=get
    caps={}
    t=START
    tasks=set()
    while t<END:
        caps[t]=cap(t)
        for c in set(caps[t]['members'])|set(CORE):
            j=month(t-201*DAY)
            while j<=t:
                tasks.add((c,j,'1d'))
                j=next_month(j)
            if c in CORE: tasks.add((c,t,'fundingRate'))
        t=next_month(t)
    (out/'caps.json').write_text(json.dumps(caps))
    try:
        with urlopen(Request('https://api.alternative.me/fng/?limit=0&format=json',headers={'User-Agent':'Meridian-Research/1.0'}),timeout=20) as r:
            mood={int(x['timestamp'])*1000:int(x['value']) for x in json.load(r)['data']}
    except Exception: mood={}
    (out/'mood.json').write_text(json.dumps(mood))
    bars,rates,missing,hashes={},{},[],{}
    with ThreadPoolExecutor(20) as pool:
        for i,(task,part,digest,err) in enumerate(pool.map(batch,sorted(tasks))):
            if i%500==0: print(i,len(tasks))
            c,t,k=task
            if err: missing.append([*task,err])
            (bars if k=='1d' else rates).setdefault(c,{}).update(part)
            hashes.update(digest)
    for name,val in [('bars',bars),('rates',rates),('missing',missing),('hashes',hashes)]:
        (out/(name+'.json')).write_text(json.dumps(val,separators=(',',':'),sort_keys=True))
    print(len(tasks),len(hashes),len(missing),len(mood))
if __name__=='__main__': fetch()
