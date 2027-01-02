"""PF173 historical attribution, no parameter selection. Run from cycle01."""
import json
import sys
from pathlib import Path
from math import fsum

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'guide810'))
import study810 as study


def index(fills):
    result = {}
    for start, coin, amount, end, net, cost in fills:
        key = start, coin, end
        if key in result:
            raise ValueError(f'duplicate {key}')
        result[key] = (amount, net - 2*cost)
    return result


def compare(old, new):
    a, b = index(old), index(new)
    common = a.keys() & b.keys()
    if any(abs(a[k][1]/a[k][0] - b[k][1]/b[k][0]) > 1e-10 for k in common):
        raise ValueError('changed unit economics')
    changed = {k for k in common if a[k][0] != b[k][0]}
    out = {}
    for label, keys in [('resized', changed), ('added', b.keys()-a.keys()), ('removed', a.keys()-b.keys())]:
        out[label] = [len(keys), fsum(b.get(k,(0,0))[1]-a.get(k,(0,0))[1] for k in keys)]
    out['fixed'] = fsum(x[1] for x in a.values())
    out['reranked'] = fsum(x[1] for x in b.values())
    out['delta'] = out['reranked']-out['fixed']
    if abs(out['delta'] - fsum(out[k][1] for k in ('resized','added','removed'))) > 1e-8:
        raise ValueError('unexplained residual')
    return out


def run():
    report = (ROOT/'guide810/Ergebnisse.md').read_text()
    table = [line.strip('|').split('|') for line in report.splitlines() if line.startswith('| PF')]
    rows = list(study.read())
    results = {}
    for i, (window, group) in enumerate(study.groups(rows)):
        for mode in (0,1):
            name = f'PF{181+2*i+mode}'
            ref, = [r for r in table if r[0].strip()==name and r[1].strip()==window]
            old = study.replay(group, mode)
            out = compare(old, study.replay(group, mode, 3))
            if len(old)!=int(ref[3]) or any(f'{out[key]:.3f}'!=ref[col].strip()
                    for key,col in [('fixed',6),('reranked',8)]):
                raise ValueError(name)
            if not mode and any(out[k][0] for k in ('resized','added','removed')):
                raise ValueError('negative control')
            results[name] = dict(window=window, **out)
    return results


if __name__ == '__main__':
    print(json.dumps(run(), indent=2, allow_nan=False))
