"""Fixed feature screens and a 4h delay on the original exit schedule."""
import csv, math
from pathlib import Path
from gt110 import load_rows

def flags(side,close,level,atr,volume,median_volume):
    if side not in (-1,1) or not all(math.isfinite(x) and x>0 for x in
                                      (close,level,atr,volume,median_volume)):
        raise ValueError('invalid inputs')
    return side*(close-level)>=.5*atr,volume>=median_volume


def delayed(t,f,bp):
    d=t['side']
    # Stop in first candle, or close on wrong side. No later information.
    if t['end']==t['start'] or d*(f['first']-f['level'])<=0:
        return None
    price=f['next']
    if d*(price-t['stop'])<=0:
        return None
    risk=abs(t['entry']-t['stop'])+.0016*t['entry']
    carry=t['funding']+d*f['rate']*f['first']
    return (d*(t['exit']-price)+carry-bp*.0001*(t['exit']+price))/risk


def data():
    with Path(__file__).with_name('features.csv').open() as f:
        features={(r['symbol'],int(r['start'])):{k:float(v) if v else None for k,v in r.items()
                  if k not in ('symbol','start')} for r in csv.DictReader(f)}
    rows=load_rows()
    for t in rows:
        a=features.pop((t['symbol'],t['start']))
        args=(t['side'],a['close'],a['level'],a['atr'],a['volume'],a['median'])
        dist,vol=flags(*args)
        assert args[0]*(args[1]-args[2])>0
        assert math.isclose(2*args[3],abs(t['entry']-t['stop']))
        t.update(dist=dist,vol=vol,combo=dist and vol,back=a['back'],obs=a['observed'],
                 wait=delayed(t,a,8),wait2=delayed(t,a,16),args=args)
    assert not features and sum(t['fast'] for t in rows)==446
    return rows


def summary(rows,rule):
    wait=rule=='wait'
    kept=[t for t in rows if (t['wait'] is not None if wait else t.get(rule,True))]
    skip=[t for t in rows if not (t['wait'] is not None if wait else t.get(rule,True))]
    pnl=[t['wait' if wait else 'base'] for t in kept]
    stress=sum(t['wait2' if wait else 'stress'] for t in kept)
    return (len(kept),sum(t['fast'] for t in kept),sum(t['fast'] for t in skip),
            sum(t['base']>0 for t in skip),sum(max(0,t['base']) for t in skip),sum(pnl),
            stress,sum(sorted(pnl)[:-10]))


if __name__=='__main__':
    rows=data()
    for name,panel in [('all',rows),('down',[t for t in rows if t['state']==-1]),
                       ('2025',[t for t in rows if t['year']==2025]),
                       ('2026',[t for t in rows if t['year']==2026])]:
        print(name)
        for rule in ('original','dist','vol','combo','wait'):
            print(rule,*(round(x,3) for x in summary(panel,rule)))
        for fast in (True,False):
            group=[t for t in panel if t['fast']==fast]
            print('fast',fast,'count',len(group),'first',sum(t['back']==1 for t in group),
                  'six',sum(bool(t['back']) for t in group),'incomplete without return',
                  sum(t['obs']<6 and not t['back'] for t in group),
                  'before exit bar',sum(0<t['back']<=(t['end']-t['start'])//14400 for t in group))
