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
@lru_cache(None)
def read(c,k,t):
    period='daily' if len(t)==10 else 'monthly'
    f='1h' if k=='markPriceKlines' else ''
    key=f'{period}/{k}/{c}/'+('1h/' if f else '')+f'{c}-{f or k}-{t}.zip'
    for i in range(3):
        try:
            with urllib.request.urlopen('https://data.binance.vision/data/futures/um/'+urllib.parse.quote(key),timeout=12) as res:
                z=zipfile.ZipFile(io.BytesIO(res.read()))
                lines=z.read(z.namelist()[0]).decode('utf-8-sig').splitlines()
            if k=='metrics':
                return {r['create_time']:float(r['sum_open_interest']) for r in csv.DictReader(lines) if r['sum_open_interest']}
            if k=='bookDepth':
                return {(r['timestamp'],int(float(r['percentage']))):float(r['notional']) for r in csv.DictReader(lines) if abs(float(r['percentage']))==1}
            return {int(r[0])//1000:([int(r[1]),float(r[2])] if not f else float(r[1])) for r in csv.reader(lines) if r and r[0].isdigit()}
        except Exception as e:
            if getattr(e,'code',0)==404: break
            if i==2: print(key,type(e).__name__,flush=True)
            time.sleep(i+1)
    return {}

@lru_cache(None)
def archive(c,m):
    if not ('2021-12'<=m<'2026-12' and c.endswith('USDT') and c.isalnum()):
        raise ValueError((c,m))
    key=f'{c}/1h/{c}-1h-{m}.zip'
    for attempt in range(3):
        try:
            with urllib.request.urlopen('https://data.binance.vision/data/futures/um/monthly/klines/'+urllib.parse.quote(key),timeout=12) as res:
                with zipfile.ZipFile(io.BytesIO(res.read())) as z:
                    rows=csv.reader(z.read(z.namelist()[0]).decode().splitlines())
                    return {int(r[0]):list(map(float,r[1:5])) for r in rows if r and r[0].isdigit()}
        except Exception as exc:
            if attempt==2:
                print(key,type(exc).__name__)
            time.sleep(1)
    return {}

def extend(r):
    c,d=r['coin'],r['day']
    assert c.isalnum() and c.endswith('USDT')
    start=datetime.fromisoformat(d).replace(tzinfo=timezone.utc)
    ok=job(r) if r['inst'] else None
    if d>='2026-11-24':return [c,d,[],[],ok]
    hours=[start+timedelta(hours=h) for h in range(120,169)]
    bars=[archive(c,str(t)[:7]).get(int(t.timestamp()*1000)) for t in hours]
    months=sorted({str(t)[:7] for t in hours})
    t0=int(start.timestamp())
    rates={t:v for m in months for t,v in read(c,'fundingRate',m).items() if 120*3600<=t-t0<=168*3600}
    marks={t:v for m in months for t,v in read(c,'markPriceKlines',m).items() if t in rates}
    return [c,d,bars,sorted([(t-t0)//3600,*v,marks.get(t)] for t,v in rates.items() if (t-t0)%3600==0),ok]

if __name__=='__main__':
    i=int(sys.argv[1])
    with open('jobs.csv') as f: jobs=list(csv.DictReader(f))
    with ThreadPoolExecutor(5) as pool,open(f'bundle{i}.jsonl','w') as f:
        for x in pool.map(extend,jobs[i::8]):
            print(json.dumps(x,separators=(',',':'),allow_nan=False),file=f)
