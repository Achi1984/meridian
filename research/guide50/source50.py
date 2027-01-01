"""Public BTC liquidation snapshots, BTC OI and synchronized Guide20 opens."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
import csv, gzip, hashlib, json, math, sys, time, urllib.request

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'guide20'))
from markets import MARKETS,fetch


def peak(secs):
    s = sorted(set(secs))
    j = out = 0
    for i,x in enumerate(s):
        while x-s[j] >= 60:
            j += 1
        out = max(out,i-j+1)
    return out


def liquidation(day,digest,base):
    url = 'https://datasets.tardis.dev/v1/binance-futures/liquidations/'+day.replace('-','/')+'/BTCUSDT.csv.gz'
    for i in range(3):
        try:
            with urllib.request.urlopen(url,timeout=30) as f:
                raw = f.read(20000000)
            break
        except Exception:
            if i==2:
                raise
            time.sleep(i+1)
    if hashlib.sha256(raw).hexdigest()!=digest:
        raise ValueError('revised source '+day)
    buckets = [{1:[],-1:[]} for _ in range(24)]
    for r in csv.DictReader(gzip.decompress(raw).decode().splitlines()):
        t,u = (int(r[k])//1000000-base for k in ('timestamp','local_timestamp'))
        if not (0<=t<86400 and t//3600==u//3600 and max(t%3600,u%3600)<900):
            continue
        if r['symbol']!='BTCUSDT' or r['exchange']!='binance-futures':
            raise ValueError('venue')
        v = float(r['price'])*float(r['amount'])
        if not math.isfinite(v) or v<0:
            raise ValueError('size')
        buckets[t//3600][{'buy':1,'sell':-1}[r['side']]].append((t,v))
    return [[(len(a),peak(x[0] for x in a),sum(x[1] for x in a))
             for a in (b[1],b[-1])] for b in buckets]


def day_data(pin):
    digest,key = pin.split()
    day = key.split('/')[-1][:10]
    base = int(datetime.fromisoformat(day).replace(tzinfo=timezone.utc).timestamp())
    try:
        liq = liquidation(day,digest,base)
    except urllib.error.HTTPError as error:
        if error.code!=503:
            raise
        # A transport failure can use only the archived cluster direction.
        # Non-clusters have no documented dominant side in the backup.
        with open('ref140.csv') as f:
            liq = [dict(backup=-int(x['side']),reports=int(x['reports']))
                   for x in csv.DictReader(f) if x['time'][:10]==day]
        assert len(liq)==24
    lines,h = fetch('daily/metrics/BTCUSDT/BTCUSDT-metrics-'+day)
    hashes,oi,prices = [h],{},[]
    for r in csv.DictReader(lines):
        t = int(datetime.fromisoformat(r['create_time']).replace(tzinfo=timezone.utc).timestamp())-base
        if r['symbol']!='BTCUSDT' or t in oi:
            raise ValueError('OI identity')
        if t%3600 in (300,900):
            q = float(r['sum_open_interest'])
            if math.isfinite(q) and q>0:
                oi[t]=q
    for s in MARKETS:
        symbol = s+'USDT'
        lines,h = fetch(f'daily/klines/{symbol}/5m/{symbol}-5m-{day}')
        hashes.append(h)
        values = {}
        for r in csv.reader(lines):
            if not r[0].isdigit():
                continue
            t = int(r[0])//1000-base
            v = float(r[1])
            if not math.isfinite(v) or v<=0 or t in values:
                raise ValueError('price')
            values[t] = v
        prices.append(values)
    out = []
    for i,b in enumerate(liq):
        t=i*3600
        row=[base+t,b,oi.get(t+300),oi.get(t+900)]
        if isinstance(b,dict) or b[0][2]!=b[1][2]:
            row.append([[v.get(t+m*60) for m in (0,15,20,55)] for v in prices])
        out.append(row)
    return [day,hashes,out]


def btc(month):
    lines,h = fetch('monthly/klines/BTCUSDT/1h/BTCUSDT-1h-'+month)
    return [month,h,[[int(r[0])//1000,r[4]] for r in csv.reader(lines) if r[0].isdigit()]]


if __name__=='__main__':
    group = int(sys.argv[1])
    pins = Path('pins.txt').read_text().splitlines()
    months = ['2023-12']+[p.split('/')[-1][:7] for p in pins]
    with ThreadPoolExecutor(3) as pool:
        for fn,keys in ((btc,months),(day_data,pins)):
            for record in pool.map(fn,keys[group::8]):
                print(json.dumps(record,separators=(',',':')),flush=True)
