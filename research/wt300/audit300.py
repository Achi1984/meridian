"""Cross-check every candidate, even if portfolio occupancy later skips it."""
from precise300 import precise
from math import isclose
import csv
from compare300 import collect,cast,candidate,Path,json,stamp,BAR,ARMS,COSTS,span,signals,ORIGIN
from oracles.pnl300_ref import net
from importlib.util import find_spec
if find_spec("oracles.exit300_ref"):
    from oracles.exit300_ref import exit_ref
else:
    exit_ref=None
from validate import replay

def audit(data,rows):
    n=0
    mismatches=[]
    for row in rows:
        j=row['j']
        for arm in ARMS:
            x=row[arm]
            last=x['last']
            frames=[b[:3] for b in data['bars'][j:last+1]]
            decimal=precise(frames,x["side"],arm=="secure")
            if not decimal or decimal[0]!=last-j or abs(decimal[1]-x["price"])>1e-10:
                mismatches.append([j,arm,decimal])
            hit=exit_ref(frames,x['side'],arm=='secure') if exit_ref else decimal
            assert hit and hit[0]==last-j and isclose(hit[1],x['price'],rel_tol=1e-12),(j,arm,hit,x)
            carry=[(data['bars'][t][0],data['rates'][t]) for t in range(j+1,last+1) if t in data['rates']]
            for bp,value in zip(COSTS,x['net']):
                expected=net(frames[0][0],hit[1],x['side'],carry,bp)
                assert abs(expected-value)<1e-12,(j,arm,bp)
            n+=1
    return dict(claude_exits=n if exit_ref else 0,exits=n,net=n*len(COSTS),decimal_differences=mismatches)

def prior(data):
    rows=[]
    with open('../wt270/bounds_inputs.csv') as f:
        for x in csv.DictReader(f):
            k=(int(x['t'])-stamp(2026,9,30))//BAR-2
            r=candidate(data,k,int(x['direction']),bool(int(x['optional'])))
            assert abs(r['follow']['net'][0]-float(x['r']))<1e-12
            rows.append(r)
    old=json.loads(Path('../wt270/bounds.json').read_text())['combined']['limits']
    s=span(rows,'follow')
    for key,limits in zip(('end','double','triple'),old):
        for a,b in zip(s[key],limits):assert abs(a-b)<1e-10
    return len(rows)

if __name__=='__main__':
    data=cast(json.loads(Path('context.json').read_text()))
    rows,_,counts,_=collect(data)
    groups=signals(((t,rx,d) for m in range(6,10)
                    for h,records in json.loads(Path(f'hours{m}.json').read_text()).values()
                    if h for t,e,rx,d in records),ORIGIN)
    c,path=replay(groups,data,ORIGIN)
    for k in ['burst','primary','confirmed']:assert c.get(k,0)==counts.get(k,0)
    # Event identity independent of state. Never treat this diagnostic path as observed.
    accepted=[]
    for r in rows:
        if not r['optional'] and (not accepted or r['j']>accepted[-1]['follow']['last']):
            accepted.append(r)
    assert len(accepted)==len(path)
    for x,r in zip(path,accepted):
        assert x['t']==ORIGIN+r['j']*BAR and x['d']==r['d']
        assert x['exit']==ORIGIN+r['follow']['last']*BAR
    result=audit(data,rows)
    if Path('../wt270/context.json').exists():
        result['prior_candidates']=prior(cast(json.loads(Path('../wt270/context.json').read_text())))
    result['known_signals']=c['confirmed']
    print(result)
    Path('audit.json').write_text(json.dumps(result,indent=2)+'\n')
