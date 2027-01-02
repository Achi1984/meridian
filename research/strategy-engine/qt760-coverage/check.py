"""Offline diagnostic #3969. No NAV, PnL or trading-rule computation."""
import csv
import hashlib
import json
import subprocess
from collections import Counter
from datetime import datetime, timedelta
from decimal import Decimal
from itertools import product
from pathlib import Path

ROOT = Path(__file__).resolve().parent
COSTS = ('net','stress')
MODES = ('kelly','vol','cap')
DELAYS = ('1','5','15')


def load():
    data = {}
    for name,s in json.loads((ROOT/'sources.json').read_text()).items():
        local = ROOT/'input'/name
        raw = local.read_bytes() if local.exists() else subprocess.check_output(
            ['git','show',s['commit']+':'+s['path']],cwd=ROOT)
        if hashlib.sha256(raw).hexdigest()!=s['sha256']:
            raise ValueError('input drift: '+name)
        data[name[:-4]] = list(csv.DictReader(raw.decode().splitlines()))
    return data


def event(r):
    t = datetime.strptime(r['start'],'%Y-%m-%d %H:%M:%S')
    if not (2022<=t.year<=2026 and t.month<12 and r['symbol'] in ('ALGO','XRP')):
        raise ValueError('calendar')
    return (t,r['symbol'])


def unique(keys):
    keys = list(keys)
    if len(set(keys))!=len(keys):
        raise ValueError('duplicate key')
    return set(keys)


def quantity(x):
    v = Decimal(x)
    if not v.is_finite() or v<0:
        raise ValueError('quantity')
    return v


def check(d):
    signals = unique(event(r) for r in d['groups'])
    unique(t for t,s in signals)  # curve has no symbol
    # inputs720.trades takes both symbols from QT680 AND old XRP from QT700.
    ledger = [r for r in d['qt680'] if (r['symbol'],r['side']) in
              [('ALGO','1'),('XRP','-1')]]
    ledger += [r for r in d['qt700'] if r['symbol']=='XRP']
    ledger = [r for r in ledger if datetime.fromisoformat(r['start']).month<12]
    orders = unique(event(r) for r in ledger)
    if orders!=signals or len(signals)!=126:
        raise ValueError('reference calendar')
    filled = unique(event(r) for r in ledger if quantity(r['entry'])>0)
    end = {t:t+timedelta(minutes=120) for t,s in filled}
    history = {t:sum(e<t for e in end.values()) for t in end}
    expected = {(c,t) for c in COSTS for t in end}
    for r in d['curve']:
        t = datetime.fromisoformat(r['start'])
        k = (r['cost'],t)
        if k not in expected or datetime.fromisoformat(r['end'])!=end[t] or int(r['history'])!=history[t]:
            raise ValueError('curve')
        expected.remove(k)
    if expected:
        raise ValueError('curve missing')
    eligible = {x for x in filled if history[x[0]]>=30}
    paths = {k:{} for k in product(COSTS,MODES,DELAYS)}
    for c in COSTS:
        for r in d[c]:
            k = (r['cost'],r['mode'],r['delay'])
            e = event(r)
            if k[0]!=c or k not in paths or e not in eligible or e in paths[k]:
                raise ValueError('path key')
            a,b = quantity(r['target']),quantity(r['filled'])
            if b>a:
                raise ValueError('overfill')
            paths[k][e] = 'no_target' if not a else 'miss' if not b else 'partial' if b<a else 'full'
    if any(set(p)!=eligible for p in paths.values()):
        raise ValueError('missing event')
    out = {'paths':len(paths),'rows':sum(map(len,paths.values())),
           'exact_exit_boundaries':sum(t in end.values() for t in end)}
    for label,discovery in [('history',False),('selection',True)]:
        cohort = {x for x in signals if (x[0].year==2026)==discovery}
        events = cohort & eligible
        block = out[label] = dict(signals=len(cohort),no_reference_fill=len(cohort-filled),
                                warmup=len((cohort & filled)-eligible),eligible=len(events))
        for delay in DELAYS:
            views = [p for k,p in paths.items() if k[2]==delay]
            # Require event-by-event agreement before compressing six variants.
            if any(len({v[e] for v in views})!=1 for e in events):
                raise ValueError('cannot pool statuses')
            block[delay] = dict(Counter(views[0][e] for e in events))
    return out


if __name__=='__main__':
    print(json.dumps(check(load()),indent=2,sort_keys=True))
