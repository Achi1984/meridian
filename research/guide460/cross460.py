"""Optional rerun with the two agent references and Guide260 raw files."""
import json
from math import isclose
from study460 import read,inputs,risk,state,ROOT
import btc_ref,risk_ref

pairs=read('btc.csv')
for p in pairs:
    assert state(p['prior'],p['current'])==btc_ref.state(p['prior'],p['current'])
data=inputs()
count=0
for y in range(2024,2027):
    raw=json.loads((ROOT/f'guide260/part{y}').read_text())
    for coin in ('WLD','ALGO'):
        bars=raw[coin][0]
        index={b[0]:i for i,b in enumerate(bars)}
        for r in data:
            if r['coin']==coin and r['start'] in index:
                i=index[r['start']]
                actual=risk_ref.size([b[4] for b in bars[i-49:i]])
                assert isclose(actual,risk(r,True),abs_tol=1e-9)
                count+=1
assert count==1701 and len(pairs)==322
print(count,len(pairs))
