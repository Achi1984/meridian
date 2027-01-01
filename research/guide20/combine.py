"""Combine hourly reversal and native 4h trend. Retain both source digests."""
from report import collect, score
from pathlib import Path
import json

rows, meta = collect(['hourly.txt'])
native, direct = [], {}
for line in Path('native.txt').read_text().splitlines():
    if line.startswith('META '):
        s,y,n,f,h = json.loads(line[5:])
        assert (s,y) not in direct and (n*4,f)==tuple(meta[s,y][:2])
        direct[s,y] = h
    else:
        _,s,y,t = line.split(' ',3)
        row = json.loads(t)
        assert abs(score(row)-row.pop('net'))<1e-8
        assert abs(score(row,16)-row.pop('stress'))<1e-8
        row.pop('risk')
        native.append(dict(symbol=s,year=int(y),**row))
assert set(direct)==set(meta)
with open('ledger.txt','w') as f:
    for (s,y),vals in sorted(meta.items()):
        print('META',json.dumps([s,y,*vals,direct[s,y]]),file=f)
        for t in native+[x for x in rows if x['lane']!='trend']:
            if (t['symbol'],t['year']) != (s,y):
                continue
            print('FILL',s,y,json.dumps({k:v for k,v in t.items() if k not in ('symbol','year')},separators=(',',':')),file=f)
