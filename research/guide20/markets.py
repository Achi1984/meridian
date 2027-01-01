"""Public archives only. No account, orders or runtime integrations."""
import csv, io, json, math, sys, time, urllib.request, zipfile
from hashlib import sha256
from datetime import datetime, timezone
from statistics import median, mean
from concurrent.futures import ThreadPoolExecutor
from flush20 import scan

MARKETS = 'BTC ETH SOL BNB XRP ADA DOGE AVAX LINK DOT LTC BCH TRX ATOM NEAR APT ARB OP ALGO WLD'.split()
ROOT = 'https://data.binance.vision/data/futures/um/'


def fetch(path):
    for attempt in range(3):
        try:
            with urllib.request.urlopen(ROOT+path+'.zip', timeout=18) as res:
                raw = res.read(4000000)
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                data = z.read(path.split('/')[-1]+'.csv').decode().splitlines()
            return data, sha256(raw).hexdigest()
        except Exception:
            if attempt == 2:
                raise
            time.sleep(2**attempt)


def utc(y,m=1):
    return int(datetime(y,m,1,tzinfo=timezone.utc).timestamp())


def history(s,y):
    bars, rates, periods, hashes = [], {}, {}, []
    end = utc(2026,12) if y == 2026 else utc(y+1)
    for m in range(1,12 if y==2026 else 13):
        for kind,name in [(f'klines/{s}/1h','1h'),(f'fundingRate/{s}','fundingRate')]:
            path = f'monthly/{kind}/{s}-{name}-{y}-{m:02}'
            data,digest = fetch(path)
            hashes.append(digest)
            for i,row in enumerate(csv.reader(data)):
                if not i and not row[0].isdigit():
                    continue
                ms = int(row[0])
                t = ms//3600000*3600
                if name=='1h':
                    o,h,l,c,v = map(float,row[1:6])
                    if not (ms==t*1000 and all(math.isfinite(x) for x in (o,h,l,c,v))
                            and 0<l<=min(o,c)<=max(o,c)<=h and v>=0):
                        raise ValueError(f'bar {t}')
                    bars.append((t,o,h,l,c,v))
                else:
                    hours,rate = int(row[1]),float(row[2])
                    if (hours not in (1,2,4,8) or not abs(rate)<1 or ms-t*1000>60000
                            or t in rates or not utc(y)<=t<end):
                        raise ValueError(f'rate {t}')
                    rates[t],periods[t] = rate,hours
    if [b[0] for b in bars]!=list(range(utc(y),end,3600)):
        raise ValueError('hour gap')
    stamps = sorted(rates)
    if (stamps[0]!=utc(y) or end-stamps[-1]>periods[stamps[-1]]*3600
            or any(t-p!=periods[t]*3600 for p,t in zip(stamps,stamps[1:]))):
        raise ValueError('funding gap')
    return bars,rates,periods,hashes


def snapshots(s,bars):
    days = set()
    for i in range(21,len(bars)):
        t,o,h,l,c,v = bars[i]
        if v<=3*median(b[5] for b in bars[i-20:i]):
            continue
        a = mean(max(bars[j][2],bars[j-1][4])-min(bars[j][3],bars[j-1][4])
                 for j in range(i-20,i))
        if abs(o-c)>3*a:
            for stamp in range(t-3*3600,t+3601,3600):
                days.add(datetime.fromtimestamp(stamp,timezone.utc).date().isoformat())
    oi, hashes, missing = {}, {}, []
    for day in sorted(days):
        try:
            lines,digest = fetch(f'daily/metrics/{s}/{s}-metrics-{day}')
            tmp = {}
            for row in csv.DictReader(lines):
                t = int(datetime.fromisoformat(row['create_time']).replace(tzinfo=timezone.utc).timestamp())
                if t%3600==0 and row['symbol']==s:
                    q = float(row['sum_open_interest'])
                    if t in tmp:
                        raise ValueError('duplicate OI')
                    if math.isfinite(q) and q>0:
                        tmp[t] = q
            oi.update(tmp)
            hashes[day] = digest
        except Exception as e:
            missing.append([day,str(e)[:80]])
    return oi,hashes,missing


def trend(bars,rates,periods):
    four = [(w[0][0],w[0][1],max(b[2] for b in w),min(b[3] for b in w),w[-1][4])
            for w in (bars[i:i+4] for i in range(0,len(bars),4))]
    trades,side,last = [],0,None
    for i,(t,o,h,l,c) in enumerate(four):
        if not side and i>=56 and last is not None:
            prior = four[i-56:i-1]
            price = four[i-1][4]
            d = int(price>max(b[2] for b in prior))-int(price<min(b[3] for b in prior))
            dist = 2*mean(max(four[j][2],four[j-1][4])-min(four[j][3],four[j-1][4])
                          for j in range(i-20,i))
            if d and d*last<=.0005 and .0016*o<.1*dist:
                entry,side,start,funding = o,d,t,0.
                stop = initial = o-d*dist
        for j in range(i*4,i*4+4):
            ts,a,b,z,close,_ = bars[j]
            if ts in rates:
                last = rates[ts]*8/periods[ts]
                if side and ts>start:
                    funding -= side*rates[ts]*bars[j-1][4]
            if not side:
                continue
            hit = z<=stop if side==1 else b>=stop
            if hit or j==len(bars)-1:
                px = (min(a,stop) if side==1 else max(a,stop)) if hit else close
                trades.append(dict(lane='trend',start=start,end=ts,side=side,entry=entry,
                                   exit=px,stop=initial,funding=funding,forced=not hit))
                side = 0
        if side:
            w = four[i-19:i+1]
            stop = max(stop,min(x[3] for x in w)) if side==1 else min(stop,max(x[2] for x in w))
    return trades


def run(key):
    s,y = key
    try:
        b,r,p,hashes = history(s,y)
        trades = trend(b,r,p)
        oi,files,missing = snapshots(s,b)
        events,counts = scan(b,r,oi)
        digest = sha256(json.dumps([hashes,files],sort_keys=True).encode()).hexdigest()
        return [s,y,len(b),len(r),len(files),missing,counts,digest,trades+events]
    except Exception as exc:
        return [s,y,'ERROR',repr(exc)]


if __name__=='__main__':
    group = int(sys.argv[1])
    keys = [(s+'USDT',y) for s in MARKETS[group::4] for y in (2024,2025,2026)]
    with ThreadPoolExecutor(3) as pool:
        for record in pool.map(run,keys):
            print('META',json.dumps(record[:8]),flush=True)
            if len(record)==9:
                for trade in record[-1]:
                    print('FILL',record[0],record[1],json.dumps(trade,separators=(',',':')))
