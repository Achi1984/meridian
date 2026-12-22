"""Refill all vacancies when removing each eligible coin. Same 24-month setup."""
from collections import defaultdict
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys
from replay108 import correlations, prepare, simulate, FIRST, LAST, MID


def check(folder, out):
    meta=json.loads((folder/'manifest.json').read_text())
    signals=defaultdict(list)
    data={}
    for c in sorted(set(meta['candidates']).intersection(meta['markets'])):
        if not c.isalnum():
            raise ValueError('bad coin')
        raw=(folder/(c+'.json')).read_bytes()
        if sha256(raw).hexdigest()!=meta['markets'][c]['sha256']:
            raise ValueError('hash mismatch '+c)
        data[c]=prepare(c,json.loads(raw),signals)
    for x in signals.values():
        x.sort()
    corr=correlations(data)
    out.mkdir(exist_ok=True,parents=True)
    with (out/'sensitivity.csv').open('w',newline='') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(['excluded','months','volume_filter','net','stress','max_dd_pct','fills'])
        def run(drop,start=FIRST,vol=True):
            subset={i:[s for s in x if s[1] not in drop] for i,x in signals.items()}
            r=simulate(data,subset,corr,start,LAST,'maker',vol,False)
            writer.writerow(['+'.join(sorted(drop)) or 'none',24 if start==FIRST else 12,
                            'on' if vol else 'off',round(r['net'],5),round(r['stress'],5),
                            round(r['dd'],5),r['fills']])
        run([])
        for c in sorted(data):
            run([c])
        run(['PIEVERSE','BTW'])
        # Binance contracts not in the initial OKX live panel on 2026-12-21.
        run({'BGB','HTX','JST','LEO','M','RAIN','WBT','XMR'}.intersection(data))
        run([],MID,False)
        run(['BTW'],MID,False)


if __name__=='__main__':
    check(Path(sys.argv[1]),Path(sys.argv[2]))
