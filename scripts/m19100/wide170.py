"""M19.166. Frozen 30-market transfer. Offline after one-time OI acquisition."""
import csv
from datetime import datetime, timezone
from hashlib import sha256
import io
import json
import math
from pathlib import Path
from statistics import median
import subprocess
import zipfile
from concurrent.futures import ThreadPoolExecutor

from history import guard, M
from transfer120 import STEP, END, duration
from transfer155 import CHECKS, trigger, net
from fade165 import _share
from features135 import _bars
from signals140 import confirmed
from profile160 import shape

START = 1792627200000
OKX = '5dba9b5517ea388bb595a3708ed431cf150dafe72906ee36badc9065f68dcebe'
COVERAGE = '7ecb2a24f55fe8257f820c07f6e0caeca6b136dae53136440ab5c3916bdeab1f'
TRADES = 'd8b11814f2f1a6bf05799550ac806a15c16be858bffd6495dfa78f00632a6024'


def pinned(path,digest):
    guard(END)
    data = path.read_bytes()
    if sha256(data).hexdigest()!=digest:
        raise ValueError(f'archive drift {path.name}')
    return data


def contract(s):
    return ('1000' if s=='PEPE' else '')+s+'USDT'


def day(t):
    guard(t)
    return datetime.fromtimestamp(t/1000,timezone.utc).date().isoformat()


def period(t):
    d = day(t)
    return d if d>='2026-12' else d[:7]


def zipped(path):
    guard()
    with zipfile.ZipFile(path) as z:
        name, = z.namelist()
        for row in csv.reader(io.StringIO(z.read(name).decode('utf-8-sig'))):
            if row[0] not in ('open_time','create_time'):
                yield row


def coverage(root):
    data = pinned(root/'m198final/coverage.csv',COVERAGE)
    return {r['symbol']:r for r in csv.DictReader(io.StringIO(data.decode())) if int(r['rank'])<=30}


def acquire(root=Path('/tmp')):
    """Optional preflight. Only fixed public Binance derivative metrics."""
    root = Path(root)
    folder = root/'m19170'
    folder.mkdir(exist_ok=True)
    jobs = set()
    for coin in coverage(root):
        s = contract(coin)
        for f in (root/'m198peer').glob(f'{coin}-*.json'):
            t = int(f.stem.split('-')[-1])
            if not START<=t<END:
                raise ValueError('outside panel')
            for lag in (-5,235):
                name = f'{s}-metrics-{day(t+lag*M)}.zip'
                if not (root/'m198peer'/name).exists():
                    jobs.add((s,name))
    def get(job):
        guard()
        s,name = job
        url = f'https://data.binance.vision/data/futures/um/daily/metrics/{s}/{name}'
        for path,link in ((folder/name,url),((folder/name).with_suffix('.sha256'),url+'.CHECKSUM')):
            guard()
            if not path.exists():
                result = subprocess.run(['curl','-fsSL','--retry','1','--max-time','15',link],
                                        capture_output=True,check=True)
                path.write_bytes(result.stdout)
        pinned(folder/name,(folder/name).with_suffix('.sha256').read_text().split()[0])
    with ThreadPoolExecutor(12) as pool:
        list(pool.map(get,sorted(jobs)))


def pressure(folder,s,dates,spot=False):
    data = {}
    for d in sorted(dates):
        path = folder/f'{s}-15m-{d}.zip'
        if not path.exists() and spot:
            continue
        for r in zipped(path):
            t = int(r[0])//(1000 if spot else 1)
            guard(t)
            if t in data:
                raise ValueError('duplicate pressure')
            data[t] = float(r[5]),float(r[9]),float(r[4])
    return data


def signals(root,coin,b,ref):
    idx = []
    volume = [x['volume'] for x in b]
    for i in range(100,len(b)-32):
        p = b[i-1]
        if (p['high']>=1.02*b[i-4]['open'] and p['close']<p['open'] and
                p['close']<=.995*p['high'] and p['volume']>=1.5*median(volume[i-97:i-1])):
            idx.append(i)
    dates = {period(b[i-1]['time']) for i in idx}
    perp = pressure(root/'bvol',contract(coin),dates)
    idx = [i for i in idx if perp[b[i-1]['time']][1]>.5*perp[b[i-1]['time']][0]]
    spot = pressure(root/'m198peer',coin+'USDT',{period(b[i-1]['time']) for i in idx},True)
    accepted = []
    missing = 0
    for i in idx:
        prev = b[i-1]['time']
        if prev not in spot:
            missing += 1
        else:
            v,buy,_ = spot[prev]
            if v>0 and buy<=.5*v:
                accepted.append(i)
    if (len(idx),missing,len(accepted))!=tuple(int(ref[k]) for k in ('pre_spot','spot_missing','signals')):
        raise ValueError(('coverage',coin))
    if {b[i]['time'] for i in accepted}!={int(p.stem.split('-')[-1]) for p in (root/'m198peer').glob(f'{coin}-*.json')}:
        raise ValueError('minute archive mismatch')
    extra = {period(b[i]['time']+n*STEP) for i in accepted for n in range(12)} - dates
    perp.update(pressure(root/'bvol',contract(coin),extra))
    return accepted,perp


def oi_data(root,coin,times):
    s = contract(coin)
    data = {}
    for date in sorted({day(t+lag*M) for t in times for lag in (-5,235)}):
        name = f'{s}-metrics-{date}.zip'
        path = root/'m198peer'/name
        if not path.exists():
            path = root/'m19170'/name
            pinned(path,path.with_suffix('.sha256').read_text().split()[0])
        for r in zipped(path):
            t = int(datetime.fromisoformat(r[0]).replace(tzinfo=timezone.utc).timestamp()*1000)
            if day(t)!=date or r[1]!=s or t in data:
                raise ValueError('OI date, symbol or duplicate')
            data[t] = float(r[2] or 'nan')
    return data


def flags(bars,j,perp):
    window = bars[j-16:j]
    if len(window)!=16:
        raise ValueError('profile history')
    rows = [perp[b['time']] for b in window[-4:]]
    vol,buy,close = zip(*rows)
    prior,recent = _share(vol,buy,2),_share(vol,buy,4)
    return shape(window)=='P', recent<prior, close[-1]>close[-3] and recent>.5


def panel(root=Path('/tmp')):
    root = Path(root)
    market = {s:_bars(root,s)['close'] for s in ('BTC','ETH')}
    covered = coverage(root)
    trades = csv.DictReader(io.StringIO(pinned(root/'m198final/trades.csv',TRADES).decode()))
    original = {(r['symbol'],int(r['signal']),r['rule']):(float(r['entry']),int(r['duration']))
                for r in trades if r['symbol'] in covered and r['bps']=='7'}
    matched = {}
    rows = []
    with zipfile.ZipFile(io.BytesIO(pinned(root/'m19.zip',OKX))) as archive:
        for coin,ref in covered.items():
            raw = json.loads(archive.read(f'alt-results/{coin}.json'))
            bars = raw['bars']
            rates = {int(k):v for k,v in raw['rates'].items()}
            times = [b['time'] for b in bars]
            if times!=list(range(START,END,STEP)) or not any(sorted(rates)==times[::n] for n in (16,32)):
                raise ValueError('grid')
            idx,perp = signals(root,coin,bars,ref)
            oi = oi_data(root,coin,[times[i] for i in idx])
            free = {'wait':0,'oi':0}
            for i in idx:
                t = times[i]
                guard(t+495*M)
                m = json.loads((root/f'm198peer/{coin}-{t}.json').read_bytes())['data']
                m.sort(key=lambda r:int(r[0]))
                if ([int(r[0]) for r in m]!=list(range(t,t+6*M,M)) or
                        any(r[-1]!='1' for r in m) or not float(m[5][5])>0):
                    raise ValueError('minute grid')
                x = float(m[5][1])
                a,c = [oi.get(t+d*M,0) for d in (-5,235)]
                rising = c>a if all(0<z<math.inf for z in (a,c)) else None
                for rule,h in [('wait',16),('oi',duration(bars,i,x,rising,'OI'))]:
                    if t+5*M>=free[rule]:
                        matched[coin,t,rule] = x,h
                        free[rule] = t+h*STEP
                hold = 15*duration(bars,i,x,rising,'Adaptive')
                checks = {k:trigger(bars,i,x,oi,k) for k in CHECKS}
                first = next((k for k in CHECKS if checks[k]),None)
                p,fade,strong = flags(bars,i+first//15,perp) if first else (False,False,False)
                half = bool(confirmed(t,120,market) and bars[i+7]['close']>x)
                returns = {(k,bp):v for k in (*CHECKS,hold) for bp,v in net(bars,i,x,rates,k).items()}
                rows.append(dict(coin=coin,t=t,price=x,hold=hold,returns=returns,first=first,
                                 missing=sum(v is None for v in checks.values()),p=p,fade=fade,
                                 strong=strong,half=half))
    if matched!=original:
        raise ValueError('archived trade mismatch')
    return sorted(rows,key=lambda r:(r['t'],r['coin']))


if __name__=='__main__':
    acquire()
    print(len(panel()))
