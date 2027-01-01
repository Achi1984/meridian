"""Offline, fixed QF131 reservations. Public books are not fills."""
from decimal import Decimal
from math import isclose, fsum
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'qf151'))
from gaps import collect, checked, MIN
from portfolio131 import report
from quotes import SPEC, _quote


def split(early, late):
    if early is None or late is None:
        return None
    if type(early) not in (int,float) or type(late) not in (int,float):
        raise ValueError('bad PnL')
    e,l = map(lambda x: Decimal(str(x)), (early, late))
    if not e.is_finite() or not l.is_finite():
        raise ValueError('nonfinite PnL')
    gains = max(0,e)-max(0,l)
    losses = min(0,e)-min(0,l)
    return dict(early_net=early, late_net=late, delta=float(e-l),
                profit_missed=float(max(0,-gains)), profit_saved=float(max(0,gains)),
                loss_avoided=float(max(0,losses)), extra_loss=float(max(0,-losses)))


def equivalent(a,b):
    if not isclose(a,b,abs_tol=1e-10,rel_tol=1e-10):
        raise ValueError('quote mismatch')


def leg(books, arm, side, n, when, ref):
    q = _quote(books, arm, side, n, when, True)
    if q != ref:
        raise ValueError('changed first book')
    if q['status'] != 'quoted':
        return dict(status=q['status'], missing=q.get('missing_contracts'))
    top = _quote(books, arm, side, 1, when, True)
    if top['status'] != 'quoted' or top['request'] != q['request']:
        raise ValueError('changed best price')
    key = SPEC[arm][0]+':book'
    first = next(r['obs'][key] for r in books if r['ms']==when//MIN*MIN
                 and (r['obs'].get(key) or {}).get('request') == q['request'])
    available = int(Decimal(str(first[q['side']]['levels'][0][1])))
    best = Decimal(str(top['vwap']))
    units = n*SPEC[arm][1]
    impact = side*(best*units-Decimal(str(q['notional'])))
    if impact < 0:
        raise ValueError('negative book impact')
    bp = 10000*impact/(best*units)
    equivalent(float(bp), q['impact_bp'])
    equivalent(q['fee'], q['notional']*float(SPEC[arm][2]))
    equivalent(q['net'], side*q['notional']-q['fee'])
    return dict(status='quoted', request=q['request'], delay_ms=q['delay_ms'],
                best=float(best), best_contracts=available, vwap=q['vwap'], impact_usdt=float(abs(impact)),
                impact_bp=float(abs(bp)), fee=q['fee'], actual_slippage=None, fill=None)


def detail(e, position, books):
    row = e['windows']['journal']['strict']
    arm, side = e['arm'], e['position_side']
    if (position['arm'], position['start'], position['side']) != (arm,e['position_start'],side):
        raise ValueError('position mismatch')
    size = Decimal(str(e['reserved']))
    price = Decimal(str(position['entry']))
    if not size.is_finite() or not price.is_finite() or size <= 0 or price <= 0:
        raise ValueError('invalid reservation')
    n = int(size // (price*SPEC[arm][1]))
    out = dict(arm=arm, bar=e['bar'], warning=e['status'], side=side,
               contracts=n, reserved=e['reserved'], status=row['status'], effect=None)
    if not row['early'] or not row['late']:
        if row['status']=='paired':
            raise ValueError('missing leg')
        return out
    if n < 1 or any(row[k]['contracts'] != n for k in ('early','late')):
        raise ValueError('changed size')
    for k,t in [('early',e['model_seen']), ('late',position['exit_known'])]:
        out[k] = leg(books,arm,side,n,t,row[k])
        out[k]['known'] = t
    if row['status']=='paired':
        effect = split(row['early_net'],row['late_net'])
        for key,source in [('delta','net_delta'),('profit_missed','missed_profit'),
                           ('loss_avoided','loss_avoided')]:
            equivalent(effect[key],row[source])
        out['effect'] = effect
    return out


def evaluate(journal, rows, books, begin, end):
    audit = report(**journal, rows=rows, books=books, begin=begin, end=end)
    positions = {(p['arm'],p['start']):p for p in journal['trades']+list(journal['opens'].values())}
    result = {}
    for phase, s in audit['portfolio'].items():
        cases = [detail(e,positions[e['arm'],e['position_start']],books)
                 for e in audit['exits'] if e['phase']==phase and e['selection']=='first']
        pairs = [c['effect'] for c in cases if c['effect'] is not None]
        strict = s['windows']['journal']['strict']
        if len(pairs) != strict['paired']:
            raise ValueError('pair count')
        totals = None
        if pairs:
            totals = {k:fsum(p[k] for p in pairs) for k in pairs[0]}
            equivalent(totals['delta'],strict['paired_delta'])
        result[phase] = dict(begin=s['begin'],end=s['end'], selection=s['selection'],
            missing_minutes={k:c['expected']-c['observed'] for k,c in s['coverage'].items()},
            unresolved=s['unresolved'], outcomes=strict['outcomes'], cases=cases,
            paired_only=totals, portfolio_delta=s['portfolio_delta'])
    return result


if __name__ == '__main__':
    source, folder, manifest = map(Path,sys.argv[1:])
    m = json.loads(manifest.read_text())
    checked(source,m['journal'])
    j = json.loads(source.read_text())
    if j['pins'] != m['pins']:
        raise ValueError('journal pins')
    lo,hi = m['begin'],m['end']
    rows,books = collect(folder,m['archives'],lo-MIN,hi)
    print(json.dumps(evaluate(j,rows,books,lo,hi),sort_keys=True,indent=2,allow_nan=False))
