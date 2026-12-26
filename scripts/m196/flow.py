"""M19.51/52. Only completed Binance minutes after a frozen ALGO signal."""
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
import csv, hashlib, json, sys, zipfile
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'m19'))
from ledger import guard

MIN = 60000
START, END = 1609459200000, 1797811200000
CHECKS = (10,15,20,30)


def stats(v,b,k):
    """Use exactly [0,k) and decimal sums for strict comparisons."""
    if k not in CHECKS or min(len(v),len(b)) < k:
        raise ValueError('window')
    size = [Decimal(str(x)) for x in v[:k]]
    buys = [Decimal(str(x)) for x in b[:k]]
    if any(not (a.is_finite() and x.is_finite() and 0 <= x <= a) for a,x in zip(size,buys)):
        raise ValueError('volume')
    total = sum(size)
    if not total:
        raise ValueError('empty window')
    sells = [a-x for a,x in zip(size,buys)]
    return float(sum(buys)/total), sum(sells[-5:]) < sum(sells[-10:-5])


def flows(root,times):
    guard()
    times = list(times)
    guard(*times)
    if len(set(times))!=len(times) or any(t%MIN or t<START or t+30*MIN>END for t in times):
        raise ValueError('signal grid')
    pins=json.loads((HERE.parent/'m194/pins.json').read_text())
    out={(t,k):{} for t in times for k in CHECKS}
    for market in ('spot','perp'):
        guard()
        p=root/f'ALGO_{market}_1m.npz'
        if hashlib.sha256(p.read_bytes()).hexdigest()!=pins[p.name]:
            raise ValueError(p.name)
        with np.load(p) as z:
            if not np.array_equal(z['time'],np.arange(START,END,MIN)):
                raise ValueError('calendar')
            v,b,o=z['volume'],z['buy'],z['open']
            for t in times:
                i=(t-START)//MIN
                if not np.all(np.isfinite(o[i:i+30])):
                    raise ValueError('missing minute')
                for k in CHECKS:
                    share,easing=stats(v[i:i+k],b[i:i+k],k)
                    out[t,k][market]=share
                    if market=='perp':
                        out[t,k]['easing']=easing
    return out


def audit_zero(root,times,market):
    """M19.29 stores truncated bars as zero. Check all observed zeros directly."""
    guard(*times)
    by_archive={}
    count=0
    with np.load(root/f'ALGO_{market}_1m.npz') as z:
        v=z['volume']
        for t in times:
            i=(t-START)//MIN
            for j in np.flatnonzero(v[i:i+30]==0):
                at=t+int(j)*MIN
                guard(at)
                count+=1
                d=datetime.fromtimestamp(at/1000,timezone.utc)
                key=d.strftime('%Y-%m-%d' if (d.year,d.month)==(2026,12) else '%Y-%m')
                by_archive.setdefault(key,set()).add(at)
    for key,expected in by_archive.items():
        guard()
        p=root/'cache'/f'{market}-ALGOUSDT-1m-{key}.zip'
        if hashlib.sha256(p.read_bytes()).hexdigest()!=Path(str(p)+'.CHECKSUM').read_text().split()[0]:
            raise ValueError(p.name)
        unit=1000 if market=='spot' and key>='2025-01' else 1
        with zipfile.ZipFile(p) as z:
            for row in z.read(z.namelist()[0]).splitlines():
                cells=row.split(b',')
                if not cells[0].isdigit():
                    continue
                at=int(cells[0])//unit
                if at in expected:
                    if int(cells[6])!=(at+MIN)*unit-1 or float(cells[5])!=0 or int(cells[8])!=0:
                        raise ValueError((market,at))
                    expected.remove(at)
        if expected:
            raise ValueError('unverified zero')
    return count


if __name__=='__main__':
    guard()
    root=Path(sys.argv[1])
    with (HERE.parent/'m195/signals.csv').open() as f:
        times=[int(r['signal']) for r in csv.DictReader(f)]
    data=flows(root,times)
    for market in ('spot','perp'):
        print(market,'verified zero rows',audit_zero(root,times,market))
    for k in CHECKS:
        rows=[data[t,k] for t in times]
        print(k,len(rows),sum(x['spot']>.5 for x in rows),sum(x['perp']>.5 for x in rows),
              sum(x['easing'] for x in rows))
