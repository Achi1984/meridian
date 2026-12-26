"""M19.182. Closed daily observations. Forward confirmation is diagnostic only."""
import csv
from datetime import datetime,timezone
from hashlib import sha256
import io
import math
from pathlib import Path
import zipfile

from history import guard
from phase130 import daily,phase,DAY,START,STOP,LABELS

FIRST = 1609459200000  # 2021-01-01 UTC
WARM = FIRST-31*DAY


def _early(root,symbol):
    data={}
    cache=Path(root)/'m19185/phase'
    for m in ['2020-12']+[f'{y}-{k:02}' for y in range(2021,2024) for k in range(1,13)]:
        f=cache/f'{symbol}USDT-1d-{m}.zip'
        raw=f.read_bytes()
        if sha256(raw).hexdigest()!=Path(str(f)+'.CHECKSUM').read_text().split()[0]:
            raise ValueError(f'checksum {f.name}')
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            fn,=z.namelist()
            with z.open(fn) as src:
                for r in csv.reader(io.TextIOWrapper(src,encoding='utf-8-sig')):
                    if r[0]=='open_time':
                        continue
                    t=int(r[0])
                    guard(t+DAY)
                    a,b=float(r[1]),float(r[4])
                    if (not WARM<=t<START or t%DAY or int(r[6])!=t+DAY-1 or t in data
                            or not 0<a<math.inf or not 0<b<math.inf):
                        raise ValueError('early daily bar')
                    data[t]=math.log(b/a)
    if sorted(data)!=list(range(WARM,START,DAY)):
        raise ValueError('daily grid')
    return [data[t] for t in sorted(data)]


def _series(btc,eth,origin):
    if len(btc)!=len(eth) or origin%DAY:
        raise ValueError('misaligned data')
    guard(origin+len(btc)*DAY)
    slow,fast={},{}
    for i in range(28,len(btc)):
        t=origin+i*DAY
        if t<FIRST:
            continue
        slow[t]=phase(btc[i-28:i],eth[i-28:i])[0]
        # Padding with 21 zeros preserves both sum and sum of squares.
        fast[t]=phase([0.]*21+btc[i-7:i],[0.]*21+eth[i-7:i])[0]
    return slow,fast


def build(root=Path('/tmp')):
    guard(STOP)
    btc,eth=daily(Path(root))
    return _series(_early(root,'BTC')+btc,_early(root,'ETH')+eth,WARM)


def episodes(slow,fast):
    guard()
    if not slow or slow.keys()!=fast.keys():
        raise ValueError('phase keys')
    days=sorted(slow)
    guard(days[-1])
    if (days[0]%DAY or days!=list(range(days[0],days[-1]+DAY,DAY))
            or any(slow[t] not in LABELS or fast[t] not in LABELS for t in days)):
        raise ValueError('phase grid')
    previous=None
    for t in days:
        pair=slow[t],fast[t]
        if set(pair)=={'bull','sideways'} and pair!=previous:
            complete=t+7*DAY<=days[-1]
            lag=next((k for k in range(1,8) if slow[t+k*DAY]==fast[t]),None) if complete else None
            yield dict(day=datetime.fromtimestamp(t/1000,timezone.utc).date().isoformat(),
                       t=t,slow=slow[t],fast=fast[t],censored=not complete,
                       confirmed=bool(lag) if complete else None,lag_days=lag)
        previous=pair


def report(slow,fast):
    rows=list(episodes(slow,fast))
    with open('warnings185.csv','w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=('day','t','slow','fast','censored','confirmed','lag_days'),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    return rows
