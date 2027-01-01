"""Descriptive matched comparison. Does not select or trade a strategy."""
from study270 import *


def compare(d,coins):
    contrasts = []
    for t in range(BEGIN,LIMIT):
        groups = [[],[]]
        for k in coins:
            f = features(d[k],d['BTC'],t)
            if f['flow'] and d[k][t-1][3]<=f['high']:
                r = diagnostics(d,t,k,f)
                groups[int(f['accum'])].append((int(bool(r['breakout_day'])),r['gross']))
        if all(groups):
            contrasts.append([mean(x[j] for x in groups[1])-mean(x[j] for x in groups[0]) for j in (0,1)])
    return dict(days=len(contrasts),hit_delta_pp=100*mean(x[0] for x in contrasts),
                return_delta_pp=100*mean(x[1] for x in contrasts)) if contrasts else dict(days=0)


if __name__=='__main__':
    d = collect()
    Path('matched.json').write_text(json.dumps({k:compare(d,v) for k,v in PANELS.items()},indent=2)+'\n')
