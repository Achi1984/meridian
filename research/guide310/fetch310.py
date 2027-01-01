"""Public historical data. No orders, accounts or credentials."""
from pathlib import Path
import sys, csv, gzip, hashlib, urllib.request, json, math, time
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor
from collections import defaultdict
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'guide20'))
from markets import fetch,utc


def oi(s,d):
    a,h=fetch(f'daily/metrics/{s}/{s}-metrics-{d}')
    out={}
    for r in csv.DictReader(a):
        t=int(datetime.fromisoformat(r['create_time']).replace(tzinfo=timezone.utc).timestamp())
        v=float(r['sum_open_interest'])
        assert r['symbol']==s and t not in out
        if math.isfinite(v) and v>0:
            out[t]=v
    return out,h


def direct(key):
    s,d=key
    url='https://datasets.tardis.dev/v1/binance-futures/liquidations/'+d.replace('-','/')+'/'+s+'.csv.gz'
    for i in range(3):
        try:
            with urllib.request.urlopen(url,timeout=25) as f:
                raw=f.read(20000000)
            break
        except Exception:
            if i==2:
                raise
            time.sleep(i+1)
    events=defaultdict(list)
    for r in csv.DictReader(gzip.decompress(raw).decode().splitlines()):
        t,u=[int(r[k])//1000000 for k in ('timestamp','local_timestamp')]
        assert r['symbol']==s and r['exchange']=='binance-futures'
        if t//3600==u//3600 and max(t%3600,u%3600)<900:
            usd=float(r['amount'])*float(r['price'])
            assert 0<=usd<math.inf
            events[t//3600*3600].append((t,{'buy':1,'sell':-1}[r['side']],usd))
    o,h=oi(s,d)
    flags=[]
    for t,b in events.items():
        v=sum(sign*x for _,sign,x in b)
        if not v or t+300 not in o or t+900 not in o or o[t+900]>=o[t+300]:
            continue
        side=1 if v>0 else -1
        z=sorted({ts for ts,a,x in b if a==side})
        if any(c-a<60 for a,c in zip(z,z[2:])):
            flags.append((t+900,side))
    return [s,d,hashlib.sha256(raw).hexdigest(),h,sorted(flags)]


def proxy(key):
    d,b=key
    o,h=oi('BTCUSDT',d)
    flags=[]
    for t,side in b:
        if t+300 not in o or t+3300 not in o:
            flags.append([t+3600,0])
        elif o[t+3300]<o[t+300]:
            flags.append([t+3600,side])
    return ['proxy',d,h,len(b),flags]


def run(key):
    try:
        return direct(key) if isinstance(key[1],str) else proxy(key)
    except Exception as e:
        return ['missing',key[0],key[1] if isinstance(key[1],str) else len(key[1]),str(e)[:90],[]]


if __name__=='__main__':
    y=int(sys.argv[1])
    shocks=defaultdict(list)
    keys=[]
    for m in range(1,12):
        d=f'{y}-{m:02}'
        keys.extend((s,d+'-01') for s in ('ALGOUSDT','WLDUSDT'))
        a,h=fetch(f'monthly/klines/BTCUSDT/1h/BTCUSDT-1h-{d}')
        times=[]
        for r in csv.reader(a):
            if not r[0].isdigit():
                continue
            t=int(r[0])//1000
            times.append(t)
            px=float(r[4])/float(r[1])-1
            if abs(px)>=.01:
                shocks[datetime.fromtimestamp(t,timezone.utc).date().isoformat()].append((t,1 if px>0 else -1))
        assert times==list(range(utc(y,m),utc(y,m+1),3600))
        print(json.dumps(['BTC',d,h,len(times),[]]))
    with ThreadPoolExecutor(5) as pool:
        for record in pool.map(run,keys+list(shocks.items())):
            print(json.dumps(record))
