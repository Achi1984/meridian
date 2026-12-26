"""M19.185. Earlier Binance USD-M daily signal replication. No orders.

Run python -c "import historical185 as h; h.acquire()" with curl and
internet access to populate /tmp/m19185 (existing checksummed klines
from /tmp/m195relative/cache also accepted). 240 monthly ZIPs plus ten
daily ZIPs for holes in SOL/XRP monthly klines. All SHA-256 verified.
Call signals(Path('/tmp'),slow) with decision UTC ms -> phase mapping.
Funding uses the opening price of the settlement candle as mark proxy.
"""
from concurrent.futures import ThreadPoolExecutor

from hashlib import sha256
import csv
import io
import math
from pathlib import Path
import subprocess
import zipfile

from history import guard
from short125 import DAY, STEP, NAMES
import daily175
import sideways180

START = 1640995200000
END = 1704067200000
MONTHS = tuple(f'{y}-{m:02d}' for y in (2022,2023) for m in range(1,13))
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
        old = Path(root)/'m195relative/cache'/('perp-'+name)
        if old.exists() and old.with_suffix('.zip.CHECKSUM').exists():
            return old, BASE+directory+'/'+name
    return Path(root)/'m19185'/name, BASE+directory+'/'+name


def checked(path):
    guard(END)
    data = path.read_bytes()
    if [sha256(data).hexdigest()]!=path.with_suffix('.zip.CHECKSUM').read_text().split()[:1]:
        raise ValueError('checksum '+path.name)
    return data


def supplements(root,s):
    if s in ('SOL','XRP'):
        for d in ('02-26','02-27','02-28','04-01','04-02'):
            name = f'{s}USDT-15m-2022-{d}.zip'
            yield Path(root)/'m19185'/name, BASE.replace('monthly','daily')+f'klines/{s}USDT/15m/'+name


def acquire(root=Path('/tmp')):
    guard(END)
    (Path(root)/'m19185').mkdir(parents=True,exist_ok=True)
    jobs = []
    for s in NAMES:
        for month in MONTHS:
            for funding in (True,False):
                p,url = source(root,s,month,funding)
                for suffix in ('','.CHECKSUM'):
                    path = p.with_name(p.name+suffix)
                    if not path.exists():
                        jobs.append((path,url+suffix))
        for p,url in supplements(root,s):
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
    for s in NAMES:
        for month in MONTHS:
            for funding in (True,False):
                checked(source(root,s,month,funding)[0])
        for p,_ in supplements(root,s):
            checked(p)


def rows(path):
    with zipfile.ZipFile(io.BytesIO(checked(path))) as z:
        name, = z.namelist()
        for row in csv.reader(io.StringIO(z.read(name).decode('utf-8-sig'))):
            if row[0] not in ('open_time','calc_time'):
                yield row


def settlements(events,stop=END,s=None):
    rates = {}
    previous = START-32*STEP
    for stamp,interval,rate in events:
        t = stamp//STEP*STEP
        # SOL 2022-11-10 04 UTC was tagged 2h, four hours after midnight.
        elapsed = 4 if (s,stamp,interval)==("SOL",1668052800011,2) else interval
        if (stamp-t>=1000 or interval not in (2,4,8) or not math.isfinite(rate)
                or t-previous!=elapsed*4*STEP or t>=stop):
            raise ValueError('funding gap or invalid rate')
        rates[t] = rate
        previous = t
    if previous!=stop-32*STEP:
        raise ValueError('missing final funding')
    return rates


def market(root,s):
    files = [source(root,s,m,False)[0] for m in MONTHS]
    files.extend(p for p,_ in supplements(root,s))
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
                        for r in rows(source(root,s,m,True)[0])),s=s)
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
    paid = math.fsum(prices[u]*rates[u] for u in range(t+8*STEP,t+DAY+1,8*STEP) if u in rates)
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
