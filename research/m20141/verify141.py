"""Cross-check decisions, accounting and independent weekly aggregation."""
import csv, math, sys
from pathlib import Path
from collections import defaultdict
from datetime import datetime, timezone
import attribution146, copilot146


def read(path):
    with path.open() as f:
        yield from csv.DictReader(f)


def equal(x,y):
    if not math.isclose(float(x),float(y),abs_tol=1e-6,rel_tol=0):
        raise ValueError((x,y))


def check(root,prev,btc,out,block):
    decisions={}
    for x in read(out/'flags.csv'):
        if int(x['asof'])+900000!=int(x['entry']):
            raise ValueError('lag')
        values=tuple(float(x[k]) if x[k] else None for k in ('asset','btc'))
        if block(*values)!=(x['blocked']=='True'):
            raise ValueError('flag')
        key=x['symbol'],x['entry']
        if decisions.setdefault(key,values)!=values:
            raise ValueError('inconsistent observation')
    count=0
    for era in ('early','OKX'):
        for bp in (7,14):
            rows=list(attribution146.entries(root,prev,btc,era,bp))
            count+=len(rows)
            for x in read(out/'attribution146.csv'):
                if (x['era'],int(x['bp']))!=(era,bp):
                    continue
                group=[(r['net'],r['fees'],r['funding']) for r in rows if
                       x['year'] in ('all',str(r['year'])) and x['sleeve'] in ('pair',r['sleeve'])
                       and x['regime'] in ('all',r['regime'])]
                equal(len(group),x['entries'])
                gross,fees,funding,net,mean=copilot146.decompose(group)
                for k,v in zip(('gross','fees','funding','net','mean_net'),(gross,fees,funding,net,mean)):
                    equal(v,x[k])
    scores=list(read(out/'scores.csv'))
    for x in scores:
        weeks=defaultdict(float)
        starts=defaultdict(float)
        for r in read(out/"{model}_{era}_{bp}.csv".format(**x)):
            d=datetime.fromtimestamp(int(r['exit'])/1000,timezone.utc)
            weeks[d.strftime('%G-%V')]+=float(r['pnl'])
            starts[r['symbol'],r['entry']]+=float(r['pnl'])
        for k,g in [('without5weeks',weeks),('without5entries',starts)]:
            equal(sum(g.values()),x['net'])
            vals=sorted(g.values(),reverse=True)
            equal(sum(min(v,0) for v in vals[:5])+sum(vals[5:]),x[k])
    if (len(decisions),count,len(scores))!=(322,860,20):
        raise ValueError('coverage')
    print('322 unique decisions, 860 entry accounts and 20 stress pairs verified')


if __name__=='__main__':
    import claude141
    check(*map(Path,sys.argv[1:]),claude141.block)
