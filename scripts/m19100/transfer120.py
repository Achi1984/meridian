"""M19.118. Frozen M19.86 five-market transfer, including Adaptive.

Minute-five entry; exits at OKX 15m opens, not measured fills. Funding
uses the open at every settlement strictly after entry through exit.
"""
from pathlib import Path
from statistics import median
from datetime import datetime, timezone
from hashlib import sha256
import csv
import io
import json
import math
import zipfile

import numpy as np
from history import guard, M

SYMBOLS = ('SOL','XRP','ADA','DOGE','ETH')
START, END, STEP = 1704067200000, 1797811200000, 15*M
PANELS = '2ac5ae0d70fa1d1fe76af41e7450740b7014f64ee378e959022f3191faaf8478'
AUX = '44060c0ea4dad2245c77ba40c105a7191479132f8b9cf84a98b26249a83db665'


def duration(bars, i, entry, rising, rule):
    if rule == 'Control':
        return 16
    if rule not in ('OI', 'Adaptive'):
        raise ValueError('rule')
    if bars[i+15]['close'] <= max(entry, bars[i+13]['close']):
        return 16
    if rising is None:
        raise ValueError('missing OI')
    if not rising:
        return 16
    if rule == 'Adaptive':
        for k in (20,24,28):
            price = bars[i+k-1]['close']
            if price < entry or price <= bars[i+k-3]['close']:
                return k
    return 32


def signals(folder, s, digest):
    for suffix in ('.json','_spot.npz','_perp.npz'):
        digest.update((folder/(s+suffix)).read_bytes())
    raw = json.loads((folder/(s+'.json')).read_bytes())
    b = raw['bars']
    r = {int(k):v for k,v in raw['rates'].items()}
    times = [x['time'] for x in b]
    if times != list(range(START,END,STEP)) or sorted(r) != times[::32]:
        raise ValueError('unexpected price or funding grid')
    passes = np.ones(len(b), dtype=bool)
    for source in ('spot','perp'):
        with np.load(folder/f'{s}_{source}.npz', allow_pickle=False) as z:
            if not np.array_equal(z['time'], times):
                raise ValueError('misaligned pressure series')
            vol, buy = z['volume'], z['buy']
            passes &= (vol>0) & ((buy<=.5*vol) if source=='spot' else (buy>.5*vol))
    volumes = [x['volume'] for x in b]
    indexes = []
    for i in range(100,len(b)-32):
        p = b[i-1]
        if (passes[i-1] and p['high'] >= 1.02*b[i-4]['open'] and
                p['close'] < p['open'] and p['close'] <= .995*p['high'] and
                p['volume'] >= 1.5*median(volumes[i-97:i-1])):
            indexes.append(i)
    return b, r, indexes


def quotes(folder,s,t,sources,cache):
    guard(t+480*M)
    path = folder/f'{s}-{t}.json'
    raw = path.read_bytes()
    sources[path.name] = sha256(raw).hexdigest()
    bars = sorted(json.loads(raw)['data'],key=lambda x:int(x[0]))
    if ([int(x[0]) for x in bars] != list(range(t,t+6*M,M))
            or any(x[-1]!='1' for x in bars) or not float(bars[5][5])>0):
        raise ValueError('invalid entry')
    vals = []
    for target in (t-5*M,t+235*M):
        day = datetime.fromtimestamp(target/1000,timezone.utc).date().isoformat()
        file = folder/f'{s}USDT-metrics-{day}.zip'
        if file.name not in cache:
            raw = file.read_bytes()
            sources[file.name] = sha256(raw).hexdigest()
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                name, = z.namelist()
                data = {}
                for x in csv.DictReader(io.StringIO(z.read(name).decode())):
                    ts = int(datetime.fromisoformat(x['create_time']).replace(tzinfo=timezone.utc).timestamp()*1000)
                    guard(ts)
                    if ts in data or x['symbol']!=s+'USDT':
                        raise ValueError('OI key')
                    data[ts] = x['sum_open_interest']
                cache[file.name] = data
        vals.append(float(cache[file.name].get(target) or 'nan'))
    up = vals[1]>vals[0] if all(0<v<math.inf for v in vals) else None
    return float(bars[5][1]),up


def streams(root=Path('/tmp')):
    guard()
    root = Path(root)
    out, sources = {}, {}
    digest = sha256()
    for s in SYMBOLS:
        b, rates, idx = signals(root/('m193' if s=='ETH' else 'm195transfer'),s,digest)
        cache = {}
        rows = [(i,*quotes(root/'m199transfer',s,b[i]['time'],sources,cache)) for i in idx]
        for rule in ('Control','OI','Adaptive'):
            trades = []
            free = 0
            for i,px,up in rows:
                start = b[i]['time']+5*M
                if start<free:
                    continue
                j = i+duration(b,i,px,up,rule)
                free = b[j]['time']
                guard(free)
                sell = b[j]['open']
                if not b[j]['volume']>0 or not b[i]['low']<=px<=b[i]['high']:
                    raise ValueError('unpriced trade')
                funding = sum(x['open']*rates.get(x['time'],0.) for x in b[i+1:j+1])
                returns = [(sell-px-funding-(px+sell)*bp/10000)/px for bp in (7,14)]
                trades.append((start,free,*returns))
            out[s+'_'+rule] = trades
    if digest.hexdigest()!=PANELS or sha256(json.dumps(sorted(sources.items())).encode()).hexdigest()!=AUX:
        raise ValueError('frozen archive changed')
    return out


def verify(root=Path('/tmp')):
    """Reconcile each baseline trade and account against m199out2."""
    data = streams(root)
    with (Path(root)/'m199out2'/'trades.csv').open() as f:
        rows = list(csv.DictReader(f))
    with (Path(root)/'m199out2'/'accounts.csv').open() as f:
        accounts = list(csv.DictReader(f))
    checked = 0
    for a in accounts:
        name = a['symbol']+'_'+{'oi':'OI','wait':'Control'}[a['rule']]
        reference = [r for r in rows if all(r[k]==a[k] for k in ('symbol','rule','bps'))]
        cash = 1000.
        for trade,row in zip(data[name],reference,strict=True):
            t = int(row['signal'])
            pnl = min(cash,1000.)*trade[2 if a['bps']=='7' else 3]
            if (trade[:2] != (t+5*M,t+int(row['duration'])*STEP) or
                    abs(pnl-float(row['net']))>1e-7):
                raise ValueError('trade mismatch')
            cash += pnl
            checked += 1
        if len(reference)!=int(a['trades']) or abs(cash-1000-float(a['net']))>1e-6:
            raise ValueError('account mismatch')
    if checked!=1028 or len(accounts)!=20:
        raise ValueError('coverage')
    return checked


if __name__ == '__main__':
    print(verify())
