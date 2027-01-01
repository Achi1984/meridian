"""Cross-check raw records with frozen BTC140 and Copilot. Optionally compare Kelly."""
import csv,json,sys
from datetime import datetime,timezone
from collections import Counter,defaultdict
from pathlib import Path
from lf50 import select,delayed
from lag_ref import delayed as ref

with open('ref140.csv') as f:
    reference = {int(datetime.fromisoformat(r['time']).replace(tzinfo=timezone.utc).timestamp()):r for r in csv.DictReader(f)}
assert len(reference)==840
counts=Counter()
for file in sys.argv[1:]:
    for line in Path(file).read_text().splitlines():
        day,_,lines=json.loads(line)
        if len(day)!=10:
            continue
        for row in lines:
            t,b,oi0,oi1,*prices=row
            target=reference.pop(t)
            if isinstance(b,dict):
                counts['backup']+=1
                counts['backup_cluster']+=int(b['backup']!=0)
            else:
                counts['raw']+=1
                assert sum(r[0] for r in b)==int(target['reports'])
                side=1 if b[0][2]>b[1][2] else -1
                direction=side if b[0][2]!=b[1][2] and b[int(side==-1)][1]>=3 else 0
                assert direction==-int(target['side'])
            r=select(row)
            counts['total_cluster']+=int(int(target['side'])!=0)
            if isinstance(r,str):
                continue
            assert -r['cluster']*r['side']==int(target['side'])
            btc,*alts=prices[0]
            for alt in alts:
                args=(r['side'],*btc[:2],*alt[:2])
                assert delayed(*args)==ref(*args)
                counts['lag_checks']+=1
assert not reference
print(counts)
if Path('kelly_ref.py').exists():
    from kelly_ref import weight
    hist=defaultdict(list)
    checked=0
    with open('pf_samples.csv') as f:
        for r in csv.DictReader(f):
            prior=hist[r['bp']]
            assert len(prior)==int(r['n_prior'])
            if r['moment_fraction']:
                assert abs(weight(prior)-float(r['moment_fraction']))<1e-10
                checked+=1
            prior.append(float(r['nominal_return']))
    print('Kelly matched',checked)
