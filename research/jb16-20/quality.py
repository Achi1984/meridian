"""Offline advisory checks only. Never grants or triggers execution."""
from math import isfinite
from datetime import datetime,timezone
import json,csv,sys
from pathlib import Path
CUTOFF=1798758000000 # 2027 Vienna
def scan(bars,step,first,last):
    if not (0<step and 0<=first<=last and last+step<=CUTOFF):raise ValueError('outside permitted time range')
    flags=[];prev=None
    for i,(t,o,h,l,c,v) in enumerate(bars):
        if t>=CUTOFF:raise ValueError('reserved')
        if t!=first+i*step:flags.append([t,'time_grid'])
        if not all(isfinite(x) and x>0 for x in (o,h,l,c,v)) or not l<=min(o,c)<=max(o,c)<=h:
            flags.append([t,'invalid']);prev=None;continue
        if h>=1.01*max(o,c):flags.append([t,'upper_wick'])
        if l<=.99*min(o,c):flags.append([t,'lower_wick'])
        if prev and abs(o/prev-1)>=.005:flags.append([t,'gap'])
        prev=c
    if len(bars)*step!=last+step-first:flags.append([last,'length'])
    return flags
REQUIRED=('chronology','complete_prices','independent_prices','funding','costs','execution_depth','no_overlap_bias','robustness','separate_test')
def evaluate(proof):
    if not isinstance(proof,dict) or set(proof)-set(REQUIRED):raise ValueError('schema')
    unresolved=[k for k in REQUIRED if proof.get(k) is not True]
    return dict(result='HOLD' if unresolved else 'REVIEW_ONLY',unresolved=unresolved)
def tests():
    a=[(100,10,10,10,10,1)]
    assert not scan(a,10,100,100)
    for x,label in [((101,10,10,10,10,1),'time_grid'),((100,10,9,10,10,1),'invalid'),((100,10,10,10,10,0),'invalid'),((100,10,11,10,10,1),'upper_wick'),((100,10,10,9,10,1),'lower_wick')]:
        assert [x[0],label] in scan([x],10,100,100)
    assert [110,'gap'] in scan(a+[(110,11,11,11,11,1)],10,100,110)
    assert scan([],10,100,100)
    try:scan(a,10,100,CUTOFF)
    except ValueError:pass
    else:raise AssertionError
    assert evaluate({})['result']=='HOLD'
    for k in REQUIRED:
        good=dict.fromkeys(REQUIRED,True)
        assert evaluate(good)['result']=='REVIEW_ONLY'
        for v in [None,False,1,'yes']:
            good[k]=v;assert evaluate(good)['unresolved']==[k]
if __name__=='__main__':
    if not __debug__:raise SystemExit('assertions required')
    tests()
    import zipfile
    base=Path(sys.argv[1]);z=zipfile.ZipFile(base/'final.zip')
    allflags=[]
    for venue,start,end in [('bin',1780099200000,1796083200000),('okx',1792627200000,1797811200000)]:
        for coin in 'ALGO BTC ENA ETC ICP LTC'.split():
            x=json.loads((base/'hist96final'/(coin+'.json')).read_bytes() if venue=='bin' else z.read('archive/output/history.json' if coin=='BTC' else 'alt-results/'+coin+'.json'))
            bars=[[b[k] for k in ('time','open','high','low','close','volume')] for b in x['bars']]
            allflags.extend([[venue,coin,*r] for r in scan(bars,900000,start,end-900000)])
    with open('flags.csv','w') as f:csv.writer(f).writerows([['venue','coin','time_ms','reason']]+allflags)
    from collections import Counter
    print(Counter(r[-1] for r in allflags))
    evidence=json.loads(Path('evidence.json').read_text())
    Path('decisions.json').write_text(json.dumps({k:evaluate(v) for k,v in evidence.items()},indent=2))
