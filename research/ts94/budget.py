"""TS94–96. Historical target exposure, no exchange or account effects."""
import csv
from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal as D
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LIMIT = D(10)
RATE = D('.055')
EXTREME = D('.105')
CAP = LIMIT / RATE
EPS = D('1e-10')  # QF51 source uses floating point
WEEK = 7 * 86400000
HOUR = 3600000
PAPER = ('ALGO-120','ALGO-240','WLD')


def load(name, digest):
    data = (ROOT/name).read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError('input changed: '+name)
    return list(csv.DictReader(data.decode().splitlines()))


def combine(required, snapshots, instant):
    """Complete synchronous snapshots only. Include explicit empty books.
    Each book maps non-overlapping leg IDs to (base asset, gross USDT).
    """
    if not required or set(snapshots) != set(required) or len(required) != len(set(required)):
        raise ValueError('coverage')
    assets = defaultdict(D)
    ids = set()
    for arm, (at, legs) in snapshots.items():
        if at != instant or type(at) != int or not isinstance(legs,dict):
            raise ValueError('time or book')
        for key,(asset,gross) in legs.items():
            value = D(str(gross))
            if not key or key in ids or not asset or not value.is_finite() or value < 0:
                raise ValueError('duplicate or invalid gross exposure')
            assets[asset] += value
            ids.add(key)
    return dict(assets)


def paper_at(lots, t, scale):
    legs = {arm:{} for arm in PAPER}
    algo = set()
    for r in lots:
        if not int(r['start']) <= t < int(r['end']):
            continue
        amount = D(r['shared'])
        arm = r['arm']
        if not amount:
            continue
        if legs[arm] or amount > D(r['request'])+EPS:
            raise ValueError('duplicate or excessive allocation')
        if arm.startswith('ALGO'):
            algo.add(r['lot'])
        # QF51 shared already splits a single ALGO order into two exit tranches.
        legs[arm][r['lot']+'-'+arm] = (arm.split('-')[0],amount*scale)
    if len(algo)>1:
        raise ValueError('overlapping ALGO lots')
    return {k:(t,v) for k,v in legs.items()}


def simulate():
    lots = load('lots.csv','ba242b58297ad4199cb8cf6a61703f220b0b3fcf1796ca1239e9ff4262e57fd3')
    picks = load('../ts87/picks.csv','072c5cd4201c0cc271362172ad9497590c1aecee870e31a554569e620f85afb5')
    universe = load('../ts87/universe.csv','4689c5cc3d764904c01170c006f02b6e507598af1b30dc0d3f526470583aa322')
    exits = {r['symbol']:int(r['deliveryDate']) for r in universe if r['candidate']=='1'}
    first = min(int(r['start']) for r in lots)
    stop = max(int(r['end']) for r in lots)
    points = {int(r[k]) for r in lots for k in ('start','end')}
    baskets = defaultdict(dict)
    for r in picks:
        key = (r['model'],int(datetime.fromisoformat(r['entry']).timestamp()*1000))
        baskets[key][r['symbol']] = D(r['weight'])
    rows = []
    for (model,week),basket in sorted(baskets.items()):
        left,right = max(first,week),min(stop,week+WEEK)
        if left>=right or sorted(basket.values()) != [D('-.25')]*2+[D('.25')]*2:
            raise ValueError('basket coverage')
        if any(exits[s]<=right for s in basket):
            raise ValueError('expiry in window')
        grid = sorted({left,right}|{t for t in points if left<t<right})
        for mode,scale,nominal in [('uncoordinated',D(1),D(1000)),('shared',D('.5'),CAP/2)]:
            for t,u in zip(grid,grid[1:]):
                snap = paper_at(lots,t,scale)
                paper = combine(PAPER,snap,t)
                p = sum(paper.values(), D(0))
                if p > CAP*scale+EPS:
                    raise ValueError('QF budget')
                snap[model]=(t,{'mom-'+s:(s.removesuffix('USDT'),abs(w)*nominal) for s,w in basket.items()})
                asset=combine(PAPER+(model,),snap,t)
                gross=sum(asset.values())
                if mode=='shared' and gross > CAP+EPS:
                    raise ValueError('shared limit')
                rows.append(dict(model=model,window='partial' if week+WEEK>stop else 'closed',
                                 entry=str(datetime.fromtimestamp(week/1000, tz=timezone.utc).date()),
                                 mode=mode,t=t,u=u,assets=asset,paper=p,gross=gross,
                                 conflicts=sum(s.removesuffix('USDT') in paper for s in basket)))
    return rows


def summary(rows):
    groups=defaultdict(list)
    for r in rows:
        groups[r['model'],r['window'],r['mode']].append(r)
    results,concentration=[],[]
    for (model,window,mode),group in sorted(groups.items()):
        common=dict(model=model,window=window,mode=mode)
        def hours(test):
            return sum(r['u']-r['t'] for r in group if test(r))/HOUR
        peak=max(r['gross'] for r in group)
        results.append(dict(**common,observed_h=hours(lambda r:True),paper_h=hours(lambda r:r['paper']>0),
                            peak_usdt=round(peak,6),loss_055=round(peak*RATE,6),loss_105=round(peak*EXTREME,6),
                            above_055_h=hours(lambda r:r['gross']*RATE>LIMIT+EPS),
                            above_105_h=hours(lambda r:r['gross']*EXTREME>LIMIT+EPS),
                            same_asset_overlap_h=hours(lambda r:r['conflicts']>0)))
        for symbol in sorted(set().union(*(r['assets'] for r in group))):
            values=[r['assets'].get(symbol,D(0)) for r in group]
            concentration.append(dict(**common,asset=symbol,peak_usdt=round(max(values),6),
                peak_share_pct=round(100*max(v/r['gross'] for v,r in zip(values,group)),6)))
    return results,concentration


def render(rows):
    import io
    buf=io.StringIO()
    writer=csv.DictWriter(buf,fieldnames=rows[0],lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue()


if __name__=='__main__':
    for name,rows in zip(['results.csv','assets.csv'],summary(simulate())):
        (ROOT/name).write_text(render(rows))
