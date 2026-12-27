"""M20.146–150. Fixed-pair attribution. Positive funding denotes expense."""
from collections import defaultdict
import csv
from hashlib import sha256
from io import StringIO
from math import fsum, isclose
from pathlib import Path
import sys

from engine import day
import replay
import risk51

PINS = {
    ('OKX',14): 'a4738ff28d80afbc5c844567728ce6389d7cec75aca9d06df1234d48ee5e59cd',
    ('OKX',7): '9ca2c85982a34eccb1e3274916a43f299fc94d082601c60a786b3c4734a511d5',
    ('early',14): '038fa56da40ae10cc2e77b3ad7f187bb556eea0dfe6cfcc86d67ffa2b9457703',
    ('early',7): 'c410e916a41ed65371ce30c8ef979f9b2f88109fbadd56981ce6201003d57ea8',
}
FIELDS = ('gross','fees','funding','net')


def totals(rows):
    result = {k:fsum(r[k] for r in rows) for k in FIELDS}
    if not isclose(result['gross']-result['fees']-result['funding'], result['net'],
                   rel_tol=0, abs_tol=1e-6):
        raise ValueError('accounting')
    return result


def consolidate(sales, prices):
    grouped = defaultdict(list)
    for r in sales:
        grouped[r['entry'], r['sleeve'], r['symbol']].append(r)
    for (t,sleeve,symbol),items in sorted(grouped.items()):
        low = replay.weight(replay.btc_window(prices,t)) < 1
        yield dict(entry=t,sleeve=sleeve,symbol=symbol,year=day(t).year,
                   regime='below' if low else 'at_or_above', **totals(items))


def entries(root,prev,btc,era,bp):
    pin = PINS[era,bp]
    raw = (prev/f'fixed_{era}_{bp}.csv').read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError('fixed journal')
    sales = []
    for r in csv.DictReader(StringIO(raw.decode())):
        a,b = int(r['entry']),int(r['exit'])
        size = float(r['size'])
        prices,rates = risk51.path(root,era,r['symbol'],a,b)
        _,net,fees,carry = list(risk51.mark(prices,rates,a,b,size,bp,set()))[-1]
        if not isclose(net,float(r['pnl']),rel_tol=0,abs_tol=1e-6):
            raise ValueError('sale')
        gross = size*(prices[b]/prices[a]-1)
        sales.append(dict(entry=a,sleeve=r['sleeve'],symbol=r['symbol'],
                          net=net,fees=fees,funding=-carry,gross=gross))
    rows = list(consolidate(sales,replay.load_btc(btc)))
    result = totals(rows)
    with (Path(replay.__file__).parent/'scenarios.csv').open() as f:
        ref, = (r for r in csv.DictReader(f) if (r['era'],int(r['bp']),r['scope'],r['model'])
                == (era,bp,'pair','fixed'))
    for k,target in [('fees',float(ref['cost'])),('funding',-float(ref['funding'])),
                     ('net',float(ref['net']))]:
        if not isclose(result[k],target,rel_tol=0,abs_tol=1e-6):
            raise ValueError(k)
    yield from rows


def summary(rows):
    groups = defaultdict(list)
    for r in rows:
        for y in ('all',r['year']):
            for leg in ('pair',r['sleeve']):
                for regime in ('all',r['regime']):
                    groups[str(y),leg,regime].append(r)
    for key,g in sorted(groups.items()):
        total = totals(g)
        yield [*key,len(g),sum(x['net']<0 for x in g),
               *[round(total[k],7) for k in FIELDS],round(total['net']/len(g),7)]


def run(root,prev,btc):
    writer = csv.writer(sys.stdout,lineterminator='\n')
    writer.writerow('era bp year sleeve regime entries losses gross fees funding net mean_net'.split())
    for era in ('early','OKX'):
        for bp in (7,14):
            for row in summary(entries(root,prev,btc,era,bp)):
                writer.writerow([era,bp,*row])


if __name__ == '__main__':
    run(*map(Path,sys.argv[1:]))
