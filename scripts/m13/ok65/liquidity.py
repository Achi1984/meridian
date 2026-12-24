"""M13.63: executed turnover before each hypothetical OKX leg, not book depth."""
import csv
from source65 import paths
import math
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ORIG = HERE.parent / 'ok60'


def prior(bars, minute, n):
    """Only [minute-n, minute). Unknown windows have no turnover estimate."""
    rows = [bars.get(str(m)) for m in range(minute-n, minute)]
    if None in rows:
        return None, None, None
    volumes = [(float(r[3]), float(r[4]) if r[4] is not None else None) for r in rows]
    if not all(0 <= v < math.inf and (q is None or 0 <= q < math.inf) for v,q in volumes):
        raise ValueError('volume')
    return (sum(v>0 for v,q in volumes), math.fsum(v for v,q in volumes),
            math.fsum(q for v,q in volumes) if all(q is not None for v,q in volumes) else None)


def legs(fill, bars):
    end = int(fill['minutes'])
    part = float(fill['partial']) if fill['partial'] else None
    if not 0 < end <= 7200 or (part is not None and not (part.is_integer() and 0<part<end)):
        raise ValueError('timing')
    start = bars['0'][0]
    amount = float(fill['amount'])
    final = bars[str(end)][0]
    if fill['reason'] == 'stop':
        final = max(final, bars[str(end-1)][0], start*1.1)
    elif fill['reason'] != 'time' or end != 7200:
        raise ValueError('unexpected exit')
    yield 'entry', 0, amount
    if part is not None:
        yield 'partial', int(part), amount*.5*bars[str(int(part))][0]/start
    yield 'exit', end, amount*(.5 if part else 1)*final/start


def key(r):
    return r['inst'].replace('-USDT-SWAP','USDT'), r['day']


def share(notional, turnover):
    return 100*notional/turnover if turnover else None


def analyze():
    with (ORIG/'fills.csv').open() as f:
        trades = {(r['coin'],r['day']):r for r in csv.DictReader(f)
                  if r['mode']=='half' and r['bp']=='10'}
    if len(trades) != 45:
        raise ValueError('cohort')
    with (ORIG/'prints.csv').open() as f:
        tapes = {(coin,day):(int(count),int(active),float(volume))
                 for coin,day,status,count,active,volume,*_ in csv.reader(f) if status=='observed'}
    for r in paths():
        k = key(r)
        if k not in trades:
            continue
        fill = trades.pop(k)
        bars = r['bars']
        orders = list(legs(fill, bars))
        if not math.isclose(sum(o[2] for o in orders)*.001,float(fill['fees']),abs_tol=1e-8):
            raise ValueError(('notional mismatch', k))
        for leg,minute,value in orders:
            ts = datetime.fromisoformat(k[1]).replace(tzinfo=timezone.utc)+timedelta(minutes=minute)
            active,volume,q = prior(bars,minute,60)
            q1 = prior(bars,minute,1)[2]
            count = match = None
            if leg == 'entry':
                count,ticks,total = tapes[k]
                if active is not None:
                    match = active==ticks and math.isclose(volume,total,rel_tol=1e-7)
                else:
                    active,volume=ticks,total
            yield dict(coin=k[0],leg=leg,utc=ts.isoformat(),model_usdt=value,
                       active_minutes_60=active,contracts_60=volume,quote_usdt_60=q,
                       share_pct_60=share(value,q), quote_usdt_1=q1,share_pct_1=share(value,q1),
                       pre_entry_prints=count,tape_match=match,depth_verified=False)
    if trades:
        raise ValueError('missing selected path')


if __name__ == '__main__':
    rows = sorted(analyze(),key=lambda r:(r['utc'],r['coin']))
    if len(rows) != 98:
        raise ValueError('leg count')
    with (HERE/'liquidity.csv').open('w') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
