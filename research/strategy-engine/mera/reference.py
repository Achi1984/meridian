"""Independent decimal accounting for Meridian #3963/#3964.

Run python reference.py [input-folder] > check.csv. Input folder contains
three archived CSVs from 6d0c4cea003fab960472739abaca878771a01d57:research/ttf330/.
No imports from the engine. Cash carries at zero interest.
"""
from csv import DictReader, writer
from datetime import date, timedelta
from decimal import Decimal as D, getcontext
from hashlib import sha256
from itertools import combinations, product
from pathlib import Path
import sys

getcontext().prec = 38
TOL = D('1e-27')
HASH = {
    'market330.csv':'94dfd793da8baa297ad894c119b0ad766fbbc813093e498d0ab9e1db34d453fe',
    'nav.csv':'f18c4889606e44fe3bbcfcc86721bb6fc58e95becbb0960c38212feb6ea5ce5a',
    're134.csv':'1cd7b39a4cab3d6e0f5725e42556ccb5b550edab3032220d23c46613dc4be04a'
}


def read(root, name, key):
    raw = (root/name).read_bytes()
    if sha256(raw).hexdigest() != HASH[name]:
        raise ValueError(name)
    rows = list(DictReader(raw.decode().splitlines()))
    indexed = {date.fromisoformat(r[key]):r for r in rows}
    assert len(indexed) == len(rows)
    return indexed


def weekly(root):
    m = read(root, 'market330.csv', 'week')
    t = read(root, 'nav.csv', 'day')
    r = read(root, 're134.csv', 'monday')
    for year in range(2024, 2027):
        first = date(year, 1, 1)
        first += timedelta(days=(-first.weekday())%7)
        for bp in (7, 21):
            window = []
            for n in range(47):
                day = first+timedelta(weeks=n)
                s = '' if bp == 7 else '3'
                a = t[day-timedelta(days=1)][str(bp)]
                b = t[day+timedelta(days=6)][str(bp)]
                row = (D(b)/D(a)-1, D(m[day]['ALGO'+s]), D(m[day]['WLD'+s]),
                       D(r[day]['base' if bp == 7 else 'stress']))
                assert all(x.is_finite() and x > -1 for x in row)
                window.append(row)
            yield (year,bp), window


def dot(a,b):
    return sum(x*y for x,y in zip(a,b,strict=True))


def allocate(series):
    assert all(len(a)==26 for a in series)
    means = [sum(a)/26 for a in series]
    dev = [[x-mu for x in a] for a,mu in zip(series,means)]
    energy = [dot(x,x).sqrt() for x in dev]
    # The common sqrt(25) in both sample volatilities cancels.
    if len(energy)==2 and all(energy):
        rho = dot(*dev)/(energy[0]*energy[1])
        denominator = sum(energy)*(1+max(D(0),rho))
        return [v/denominator if mu>0 else D(0) for v,mu in zip(reversed(energy),means)]
    return [D(1)/len(energy) if v and mu>0 else D(0) for v,mu in zip(energy,means)]


def trade(value, held, weights, rate):
    # Solve the fee equation exactly within each buy/sell orthant.
    for sign in product([-1,1],repeat=len(held)):
        post = (value+rate*dot(sign,held))/(1+rate*dot(sign,weights))
        order = [w*post-q for w,q in zip(weights,held)]
        if all(s*q>=-TOL for s,q in zip(sign,order)):
            assert abs(value-post-rate*sum(map(abs,order)))<TOL
            return post
    raise ArithmeticError('No valid sign pattern')


def simulation(weights, returns, bp):
    assert len(weights)==len(returns)==21
    rate = D(bp)/10000
    total = peak = D(1000)
    dd = D(0)
    inventory = [D(0)]*len(returns[0])
    for n,(w,r) in enumerate(zip(weights,returns)):
        assert min(w)>=0 and sum(w)<=1+TOL
        post = trade(total,inventory,w,rate)
        cash = (1-sum(w))*post
        inventory = [post*x*(1+y) for x,y in zip(w,r)]
        total = cash+sum(inventory)*(1-rate if n==20 else 1)
        assert total>0
        peak = max(peak,total)
        dd = max(dd,100*(peak-total)/peak)
    return total-1000,dd


def main(root):
    table = dict(weekly(root))
    out = writer(sys.stdout,lineterminator='\n')
    out.writerow(['year','id','mode','bp','net','dd'])
    sets = list(combinations(range(4),1))+list(combinations(range(4),2))
    for year in range(2024,2027):
        for i,cols in enumerate(sets,1):
            base = table[year,7]
            fixed = [[D(1)/len(cols)]*len(cols)]*21
            dyn = [allocate([[row[j] for row in base[n-26:n]] for j in cols])
                   for n in range(26,47)]
            for mode,wts in [('fixed',fixed),('dynamic',dyn)]:
                for bp in [7,21]:
                    returns = [[row[j] for j in cols] for row in table[year,bp][26:]]
                    pnl,dd = simulation(wts,returns,bp)
                    out.writerow([year,i,mode,bp,f'{pnl:.14f}',f'{dd:.14f}'])


if __name__ == '__main__':
    main(Path(sys.argv[1]) if len(sys.argv)>1 else Path('input'))
