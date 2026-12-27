"""M20.171–175. Passive allocation of two disjoint M20.61 cash books."""
import csv
from math import fsum, isclose
from pathlib import Path
import sys
import engine
from gate96 import metrics
from entry141 import stress


def scale(rows, algo):
    if algo not in (400, 500):
        raise ValueError('weight')
    for r in rows:
        leg = r['base']
        if (leg, r['sleeve']) not in ((engine.A,'algo'),(engine.B,'long')):
            raise ValueError('mixed sleeves')
        factor = (algo if leg == engine.A else 1000-algo) / 500
        yield dict(r, size=r['size']*factor, pnl=r['pnl']*factor)


def passes(net, delta, weeks, entries, dd):
    return min(net, delta, weeks, entries) > 0 and 0 <= dd < 15


def check(v, reference):
    for k in ('entries','net','without5weeks','dd15_pct','missing','cost','funding'):
        if not isclose(v[k], float(reference[k]), abs_tol=1e-6, rel_tol=0):
            raise ValueError('cash baseline '+k)


def compare(root, terms):
    with (Path(engine.__file__).parent/'comparison.csv').open() as f:
        ref={(r['era'],int(r['bp'])):r for r in csv.DictReader(f)
             if r['model']=='cash' and r['scope']=='pair'}
    for case in engine.inputs(terms):
        era,bp=case[:2]
        original=engine.simulate(*case,'cash')[0]
        for capital in (500,400):
            rows=list(scale(original,capital))
            v=metrics(root,era,bp,'cash','pair',rows)
            if capital==500:
                check(v,ref[era,bp])
                baseline=v['net']
            delta=v['net']-baseline
            ex=stress(rows)
            a,b=(fsum(x['pnl'] for x in rows if x['base']==k) for k in (engine.A,engine.B))
            ok=passes(v['net'],delta,v['without5weeks'],ex,v['dd15_pct'])
            yield [era,bp,capital,1000-capital,v['entries'],v['missing'], *[
                round(x,7) for x in (a,b,v['net'],delta,v['cost'],v['funding'],
                                     v['dd15_pct'],v['without5weeks'],ex)],ok]


if __name__=='__main__':
    writer=csv.writer(sys.stdout,lineterminator='\n')
    writer.writerow('era bp algo_cap rotation_cap entries missing algo_net rotation_net net delta cost funding dd15_pct without5weeks without5entries passed'.split())
    writer.writerows(compare(*map(Path,sys.argv[1:])))
