"""Reproduce the reported bounds from the compact trade ledger without network."""
import csv,json
from datetime import datetime
from math import isclose
from compare300 import calculate,ORIGIN,BAR,Path,ARMS

def ix(t):
    ms=int(datetime.fromisoformat(t).timestamp()*1000)-ORIGIN
    assert ms%BAR==0
    return ms//BAR

def read():
    out={}
    with open('opportunities.csv') as f:
        for x in csv.DictReader(f):
            t=ix(x['entry'])
            arm=x['arm']
            opt=bool(int(x['optional']))
            r=out.setdefault(t,dict(j=t,optional=opt))
            assert r['optional']==opt and arm in ARMS and arm not in r and ix(x['exit_bar'])>=t
            r[arm]=dict(last=ix(x['exit_bar']),side=int(x['direction']),armed=bool(int(x['armed'])),
                        status=x['status'],net=[float(x[k]) for k in ('net','double','triple')])
    for r in out.values():
        assert r['follow']['side']==r['secure']['side']==-r['reverse']['side']
    return [out[t] for t in sorted(out)]

def check():
    rows=read()
    with open('coverage.csv') as f: coverage=list(csv.DictReader(f))
    assert len(coverage)==2928 and all(ix(x['utc'])==96+4*i for i,x in enumerate(coverage))
    expected=json.loads(Path('results.json').read_text())
    c=expected['counts']
    assert c['hours']==sum(bool(x['sha256']) for x in coverage)
    assert c.get('possible',0)==sum(r['optional'] for r in rows)
    assert c['confirmed']==sum(not r['optional'] for r in rows)
    assert all(r['optional']==(not coverage[(r['j']-98)//4]['sha256']) for r in rows)
    actual=calculate(rows,c,expected['control'])
    assert json.loads(json.dumps(actual))==expected
    print(len(rows),'candidate groups, all portfolio bounds verified')
if __name__=='__main__':check()
