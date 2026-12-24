"""Public OKX monthly archives and historical mark candles only."""
import csv,io,zipfile,urllib.request,urllib.parse,urllib.error,hashlib,time,sys,json,gzip
from datetime import datetime,timezone,timedelta
from concurrent.futures import ThreadPoolExecutor

def month(inst,ym,kind):
    folder='swaprates' if kind=='fundingrates' else kind
    slug=urllib.parse.quote(inst)+'-'+kind+'-'+ym+'.zip'
    return 'https://static.okx.com/cdn/okex/traderecords/'+folder+'/monthly/'+ym.replace('-','')+'/'+slug+'?v=1001'

def download(url):
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url,timeout=22) as f:
                data=f.read(40_000_001)
            if len(data)>40_000_000: raise ValueError('oversize')
            return data
        except urllib.error.HTTPError as e:
            if e.code in (403,404) or attempt==2: raise
        except OSError:
            if attempt==2: raise
        time.sleep(2**attempt)

def rows(payload):
    with zipfile.ZipFile(io.BytesIO(payload)) as z:
        info,=z.infolist()
        if info.file_size>150_000_000: raise ValueError('oversize')
        with z.open(info) as f:
            yield from csv.reader(io.TextIOWrapper(f,encoding='utf-8-sig'))

import tarfile,math,statistics
def snapshot(inst,d,t):
    for sub in ('','pro/'):
        url='https://static.okx.com/cdn/okx/match/orderbook/'+sub+'L2/400lv/daily/'+d.replace('-','')+'/'+urllib.parse.quote(inst)+'-L2orderbook-400lv-'+d+'.tar.gz'
        try:
            with urllib.request.urlopen(url,timeout=22) as f,tarfile.open(fileobj=f,mode='r|gz') as tf:
                for m in tf:
                    if not m.isfile(): continue
                    e=json.loads(next(tf.extractfile(m)))
                    a=e['data'][0] if 'data' in e else e
                    ts=int(a['ts'])
                    if e['action']=='snapshot' and t<=ts<=t+60000:
                        return [ts-t,a['bids'][:50],a['asks'][0]]
                    return None
        except Exception:
            pass
    return None

def job(r):  # legacy schema retry
    inst,d=r['inst'],r['day']
    if not ('2021-12-01'<=d<='2026-11-25' and inst.replace('-','').isalnum() and inst.endswith('-USDT-SWAP')):
        raise ValueError(d)
    dt=datetime.fromisoformat(d).replace(tzinfo=timezone.utc)
    t=int(dt.timestamp()*1000)
    out=dict(coin=r['coin'],errors=[],rates=[],bars=[],book=None)
    bars={}
    out['book']=snapshot(inst,d,t)
    for k in ('candlesticks','fundingrates'):
        for ym in sorted({str(dt+timedelta(days=i))[:7] for i in range(-1 if k=='candlesticks' else 0,6)}):
            try:
                it=rows(download(month(inst,ym,k)))
                next(it)
                for a in it:
                    if not a:continue
                    if a[0]!=inst:raise ValueError('symbol')
                    candle=k=='candlesticks'
                    i,off=divmod(int(a[8 if candle else 2])-t,60000)
                    if candle and -60<=i<=7200:
                        if off or i in bars or a[9]!='1':raise ValueError('bar')
                        v=list(map(float,a[1:6]))+[float(a[6]) if a[6] not in ('None','') else None]
                        if a[7] in ('None',''):
                            if i < -1440: out['quote_proxy']=True
                            v.append((v[5] or 0.)*v[3])
                        else: v.append(float(a[7]))
                        bars[i]=v
                    if not candle and 0<=i<=7200:
                        out['rates'].append([i,off,float(a[1])])
            except Exception as e:
                out['errors'].append([ym,k,str(e)[:80]])
    if len(bars)!=7261:return out
    out['volume']=sum(bars[i][6] for i in range(-60,0))
    factors=[v[5]/v[4] for i,v in bars.items() if i<0 and v[4]>0 and v[5]]
    if factors and math.isclose(min(factors),max(factors),rel_tol=1e-6):
        out['factor']=statistics.median(factors)
    out['rates']=sorted([i,off,v,bars[i-1][3]] for i,off,v in out['rates'])
    for j in range(0,7200,60):
        block=[bars[i] for i in range(j,j+60)]
        out['bars'].append([block[0][0],max(a[1] for a in block),min(a[2] for a in block),block[-1][3]])
    out['entry_minute']=bars[0]
    out['exit']=bars[7200][0]
    return out

from functools import lru_cache
def get(c,d,k):
    assert d<date(2026,12,1) and c.endswith('USDT') and '/' not in c
    key=urllib.parse.quote(f'{k}/{c}/{c}-{k}-{d}.zip')
    for i in range(3):
        try:
            with urllib.request.urlopen('https://data.binance.vision/data/futures/um/daily/'+key,timeout=12) as res:
                z=zipfile.ZipFile(io.BytesIO(res.read()))
            rows=csv.DictReader(z.read(z.namelist()[0]).decode('utf-8-sig').splitlines())
            if k=='metrics':
                return {r['create_time']:float(r['sum_open_interest']) for r in rows if r['create_time'].endswith(':45:00') and r['sum_open_interest']}
            b={(r['timestamp'],int(float(r['percentage']))):float(r['notional']) for r in rows if abs(float(r['percentage']))==1}
            t=max(t for t,p in b if t.startswith(str(d)) and (t,-p) in b)
            return min(b[t,1],b[t,-1])
        except Exception as e:
            if getattr(e,'code',0)==404:break
            time.sleep(i+1)
    return None

from datetime import date

def collect(r):
    c,d=r['coin'],date.fromisoformat(r['day'])
    assert c.isalnum() and d<date(2026,11,26)
    series=[get(c,d+timedelta(days=i),'metrics') for i in range(5)]
    return [c,str(d),series,job(r) if r['age']=='7' else None]

if __name__=='__main__':
    i=int(sys.argv[1])
    with open('jobs.csv') as f:jobs=list(csv.DictReader(f))
    with ThreadPoolExecutor(4) as pool,open(f'bundle{i}.jsonl','w') as f:
        for x in pool.map(collect,jobs[i::8]):print(json.dumps(x,separators=(',',':'),allow_nan=False),file=f)
