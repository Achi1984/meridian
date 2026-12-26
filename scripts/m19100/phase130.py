"""M19.127. Previous 28 UTC days only. Forward observations are diagnostic only."""
import csv
from datetime import datetime, timezone
import math
from pathlib import Path
import sys

import numpy as np
from history import guard, M

QUARTER = 15*M
DAY = 96*QUARTER
START = 1704067200000  # 2024-01-01 00:00 UTC
STOP = 1797811200000   # 2026-12-21 00:00 UTC, exclusive
LABELS = ('bear','sideways','bull')


def phase(btc,eth):
    for series in (btc,eth):
        if not isinstance(series,(tuple,list)) or len(series)!=28:
            raise ValueError('28 days required')
        if any(isinstance(v,bool) or not isinstance(v,(float,int)) or not math.isfinite(v)
               for v in series):
            raise ValueError('invalid daily log return')
    r = [a*.5+b*.5 for a,b in zip(btc,eth)]
    if max(map(abs,r))>1.e300:
        scale = max(map(abs,r))
        r = [x/scale for x in r]
    norm = math.hypot(*r)
    z = math.fsum(r)/norm if norm else 0.
    return ('bear' if z<=-1 else 'bull' if z>=1 else 'sideways'), z


def daily(root=Path('/tmp')):
    guard(STOP)
    data = []
    for symbol in ('BTC','ETH'):
        with np.load(Path(root)/'m193'/f'{symbol}_perp.npz',allow_pickle=False) as bars:
            times = bars['time']
            guard(int(times.max())+QUARTER)
            if not np.array_equal(times,np.arange(START,STOP,QUARTER)):
                raise ValueError('quarter-hour grid')
            o,c = bars['open'],bars['close']
            if o.shape!=times.shape or c.shape!=times.shape:
                raise ValueError('invalid OHLC length')
            values = []
            for x,y in zip(o[::96],c[95::96]):
                if not (0 < x < math.inf and 0 < y < math.inf):
                    raise ValueError('invalid daily open/close')
                values.append(math.log(float(y)/float(x)))
            data.append(values)
    return data


def preceding(btc,eth):
    if len(btc)!=len(eth) or len(btc)*DAY+START>STOP:
        raise ValueError('coverage')
    guard(START+len(btc)*DAY)
    return {START+i*DAY:(btc[i-28:i],eth[i-28:i]) for i in range(28,len(btc))}


def windows(root=Path('/tmp')):
    return preceding(*daily(root))


def phases(root=Path('/tmp')):
    return {t:phase(*args)[0] for t,args in windows(root).items()}


def weeks_by_day(btc,eth):
    """Monday observations with a complete forward week inside the same year."""
    result = {}
    for t,(a,b) in preceding(btc,eth).items():
        label,_ = phase(a,b)
        direction = 'up' if math.fsum((x+y)*.5 for x,y in zip(a[-7:],b[-7:]))>0 else 'nonpositive'
        i = (t-START)//DAY
        time = datetime.fromtimestamp(t/1000,timezone.utc)
        y = time.year
        fwd = None
        if (time.weekday()==0 and i+7<=len(btc)
            and datetime.fromtimestamp((t+6*DAY)/1000,timezone.utc).year==y):
            fwd = math.fsum((btc[k]+eth[k])*.5 for k in range(i,i+7))
        result[t] = (y,label,direction,fwd)
    return result


def diagnostics(root=Path('/tmp')):
    data = weeks_by_day(*daily(root))
    for year in (2024,2025,2026):
        rows = [r for r in data.values() if r[0]==year]
        for idx,states in [(1,LABELS),(2,('nonpositive','up'))]:
            for state in states:
                days = sum(r[idx]==state for r in rows)
                transitions = [b[idx] for a,b in zip(rows,rows[1:]) if a[idx]==state]
                observed = [r[3] for r in rows if r[idx]==state and r[3] is not None]
                yield dict(year=year,method='phase28' if idx==1 else 'direction7',state=state,
                           days=days,day_pct=round(100*days/len(rows),6),
                           changes_out=sum(x!=state for x in transitions),
                           **{'to_'+s:transitions.count(s) if s in states else ''
                              for s in (*LABELS,'nonpositive','up')},
                           mondays=len(observed),positive_weeks=sum(v>0 for v in observed),
                           mean_fwd7_pct=round(100*math.fsum(map(math.expm1,observed))/len(observed),6)
                           if observed else None,
                           mean_fwd7_log_pct=round(100*math.fsum(observed)/len(observed),6)
                           if observed else None)


if __name__=='__main__':
    rows=list(diagnostics(Path(sys.argv[1]) if len(sys.argv)>1 else Path('/tmp')))
    writer=csv.DictWriter(sys.stdout,fieldnames=rows[0],lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
