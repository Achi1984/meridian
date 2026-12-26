"""M19.186. Binance USD-M bridge, January 2024 through November 2026.
Run python -c "import bridge190 as b; b.acquire()" with curl and internet
to verify monthly ZIPs and populate /tmp/m19190 including manifest.csv.
Use rows(source(root,s,month,False)[0]) for raw 15m candles. All monthly
archives are complete. No interpolation. Funding mark proxy is the open
of the candle at the settlement time. No orders.
"""
from concurrent.futures import ThreadPoolExecutor

from hashlib import sha256
import csv
import math
from pathlib import Path
import subprocess
from historical185 import checked, rows

from history import guard
from short125 import DAY, STEP, NAMES
import daily175
import sideways180

START = 1704067200000
END = 1796083200000
MONTHS = tuple(f'{y}-{m:02d}' for y in (2024,2025,2026) for m in range(1,13) if (y,m)<(2026,12))
BASE = 'https://data.binance.vision/data/futures/um/monthly/'


def source(root,s,month,funding):
    guard(END)
    if s not in NAMES or month not in MONTHS:
        raise ValueError('outside panel')
    pair = s+'USDT'
    if funding:
        name = f'{pair}-fundingRate-{month}.zip'
        directory = f'fundingRate/{pair}'
    else:
        name = f'{pair}-15m-{month}.zip'
        directory = f'klines/{pair}/15m'
        for cache in ('m195transfer/cache','m195relative/cache','m193/cache'):
            old = Path(root)/cache/('perp-'+name)
            if old.exists() and old.with_suffix('.zip.CHECKSUM').exists():
                return old, BASE+directory+'/'+name
    return Path(root)/'m19190'/name, BASE+directory+'/'+name


def manifest(root):
    records = []
    for s in NAMES:
        for month in MONTHS:
            for funding in (False,True):
                path,url = source(root,s,month,funding)
                records.append((s,month,'funding' if funding else '15m',
                                path.relative_to(root),url,sha256(checked(path)).hexdigest()))
    with (Path(root)/'m19190/manifest.csv').open('w',newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['symbol','month','type','relative_path','url','sha256'])
        writer.writerows(records)


def acquire(root=Path('/tmp')):
    guard(END)
    (Path(root)/'m19190').mkdir(parents=True,exist_ok=True)
    jobs = []
    for s in NAMES:
        for month in MONTHS:
            for funding in (True,False):
                p,url = source(root,s,month,funding)
                for suffix in ('','.CHECKSUM'):
                    path = p.with_name(p.name+suffix)
                    if not path.exists():
                        jobs.append((path,url+suffix))
    def fetch(job):
        guard(END)
        p,url=job
        r = subprocess.run(['curl','-fsSL','--max-time','20','--retry','1',url],capture_output=True)
        if r.returncode:
            print('missing',p.name,r.stderr[:90],flush=True)
            return
        p.write_bytes(r.stdout)
    print('requests',len(jobs),flush=True)
    with ThreadPoolExecutor(20) as pool:
        list(pool.map(fetch,jobs))
    manifest(root)


def settlements(events,stop=END):
    rates = {}
    previous = START-32*STEP
    for stamp,interval,rate in events:
        t = stamp//STEP*STEP
        if (stamp-t>=1000 or interval!=8 or not math.isfinite(rate)
                or t-previous!=interval*4*STEP or t>=stop):
            raise ValueError('funding gap or invalid rate')
        rates[t] = rate
        previous = t
    if previous!=stop-32*STEP:
        raise ValueError('missing final funding')
    return rates


def market(root,s):
    files = [source(root,s,m,False)[0] for m in MONTHS]
    bars = {}
    for p in files:
        for r in rows(p):
            t = int(r[0])
            o,h,l,c,v = map(float,r[1:6])
            if (t in bars or int(r[6])!=t+STEP-1 or not 0<l<=min(o,c)<=max(o,c)<=h<math.inf
                    or not 0<=v<math.inf or (v==0 and t%DAY in (STEP,DAY-STEP))):
                raise ValueError(('invalid bar',s,t))
            bars[t] = (o,h,c)
    if sorted(bars)!=list(range(START,END,STEP)):
        raise ValueError('incomplete bars')
    rates = settlements(((int(r[0]),int(r[1]),float(r[2])) for m in MONTHS
                        for r in rows(source(root,s,m,True)[0])))
    prices = {t:b[0] for t,b in bars.items()}
    days = [(prices[d],max(bars[t][1] for t in range(d,d+DAY,STEP)),bars[d+DAY-STEP][2])
            for d in range(START,END,DAY)]
    return days,prices,rates


def trade(s,t,prices,rates):
    entry = t+STEP
    end = entry+DAY
    guard(end)
    if t%DAY or t<START+28*DAY or end>=END:
        raise ValueError('out of sample bounds')
    x,y = prices[entry],prices[end]
    paid = math.fsum(prices[u]*rates[u] for u in (t+32*STEP,t+64*STEP,t+DAY))
    return entry,end,*[(y-x-paid-(x+y)*bp/10000)/x for bp in (7,14)],s


def signals(root,slow):
    guard(END)
    panel = {s:market(root,s) for s in NAMES}
    closes = {s:[d[2] for d in panel[s][0]] for s in NAMES}
    longs,sideways = [],[]
    for t in range(START+28*DAY,END-DAY-STEP,DAY):
        if slow.get(t) not in ('bear','bull','sideways'):
            raise ValueError(('missing phase',t))
        i = (t-START)//DAY
        s,_ = daily175.select({s:daily175.prior(panel[s][0],i) for s in NAMES})
        if s:
            longs.append(trade(s,t,*panel[s][1:]))
        if slow[t]=='sideways':
            s = sideways180.select(closes,i)
            if s:
                sideways.append(trade(s,t,*panel[s][1:]))
    return longs,sideways
