"""Recompute the evidence ledger offline. With raw inputs verify all signed pressures."""
import csv,json
from math import isclose
from pathlib import Path
from study330 import COINS,DAYS,analyze,pressure,utc,build
from oracles.pressure_ref import classify
from oracles.rank_ref import rho as reference

def load():
    groups={s:[] for s in COINS}
    with open('ledger.csv') as f:
        for record in csv.DictReader(f):
            r={k:v if k in ('market','utc','status') else int(v) if k in
               ('k','d','signal','optional','exhausted','last') else float(v) if v else None
               for k,v in record.items()}
            groups[r['market']].append(r)
    return groups

def verify(raw=False):
    if raw:
        import sys
        sys.path.append(str(Path(__file__).resolve().parents[1]/'wt300'/'oracles'))
        from exit300_ref import exit_ref
        from pnl300_ref import net
    results=json.loads(Path('results.json').read_text())
    omitted=json.loads(Path('omitted.json').read_text())
    with open('hours.csv') as f:hours=list(csv.DictReader(f))
    assert len(hours)==1512
    with open("retry.csv") as f:retry=list(csv.DictReader(f))
    assert [(x["market"],x["utc"]) for x in hours if not x["sha256"]]==[(x["market"],x["utc"]) for x in retry if x["code"]=="404"]
    checks=0
    ranks=0
    n=0
    for s,rows in load().items():
        coverage=[h for h in hours if h['market']==s]
        assert len(coverage)==504 and all(utc(96+i*4)==h['utc'] for i,h in enumerate(coverage))
        assert all(a['k']<b['k'] for a,b in zip(rows,rows[1:]))
        if raw:
            ctx=json.loads(Path(s+'context.json').read_text())
            events=json.loads(Path(s+'archive.json').read_text())
            assert build(s,events,ctx)[0]==rows
            for k in range(96,22*96):
                flow=(*ctx['bars'][k][4:6],*ctx['bars'][k+1][4:6])
                for d in (-1,1):
                    a,b=pressure(d,*flow)
                    assert classify(d,*flow)==(a>0,b<a,b<=0)
                    checks+=1
        for r in rows:
            n+=1
            if raw:
                j=r['k']+2
                last=r['last']
                bars=ctx['bars'][j:last+1]
                hit=exit_ref([x[:3] for x in bars],r['d'],False)
                assert hit and hit[0]==last-j
                carry=[(ctx['bars'][t][0],ctx['rates'][str(t)]) for t in range(j+1,last+1) if str(t) in ctx['rates']]
                for bp,name in [(7,'r'),(14,'z'),(21,'triple')]:
                    assert abs(r[name]-net(bars[0][0],hit[1],r['d'],carry,bp))<1e-12
            assert r['utc']==utc(r['k']) and r['last']>=r['k']+2
            assert r['optional']==(not coverage[(r['k']-96)//4]['sha256'])
            if r['optional']:assert r['strength'] is None and r['signal']
            else:assert r['strength']==r['notional']/r['turnover']
            assert classify(r['d'],r['volume'],r['buy'],r['next_volume'],r['next_buy'])==(
                True,bool(r['signal']),bool(r['exhausted']))
            assert r['triple']<r['z']<r['r']
        expected=results[s]
        counts=expected.pop('counts')
        assert counts.get('known',0)==sum(r['signal'] and not r['optional'] for r in rows)
        assert counts.get('optional',0)==sum(r['optional'] for r in rows)
        assert counts['hours']==sum(bool(h['sha256']) for h in coverage)
        report,subsets=analyze(rows)
        assert report==expected and json.loads(json.dumps(subsets))==omitted[s]
        for day in [None,*DAYS]:
            included=[r for r in rows if r['signal'] and not r['optional'] and r['k']//96+1!=day]
            estimate=reference([r['strength'] for r in included],[r['r'] for r in included])
            actual=(subsets[day] if day else report)['rho']
            assert (estimate is actual is None) or isclose(estimate,actual,abs_tol=1e-12)
            ranks+=1
    print(dict(rows=n,pressure=checks,rank_checks=ranks))

if __name__=='__main__':
    import sys
    verify('--raw' in sys.argv)
