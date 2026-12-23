"""Freeze only pre-entry observations. Run in study directory with #2299 and #2295 paths."""
import csv
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo


def prepare(adaptive, flow):
    for name, digest in [('entries.csv','3abfeb340dd85f4970213699fe5076d8870a4972443a9a62ebca41c392a9143b'),
                         ('data.jsonl','79c7fac9788f6a1ebf89ea5e3256242aa505b5e38f1951d2f7a30d94666a0437'),
                         ('ledger.csv','0a6c8fe991c2a7f364eaf24d8824f666fc1b35153cf42e1037ca7678f26a21aa')]:
        assert hashlib.sha256((adaptive/name).read_bytes()).hexdigest()==digest
    for line in (flow/'inputs.sha256').read_text().splitlines():
        digest,name = line.split()
        if name.startswith('sample'):
            assert hashlib.sha256((flow/name).read_bytes()).hexdigest()==digest
    rates = {(r['day'],r['coin']):r['funding'] for p in flow.glob('sample*.jsonl')
             for r in map(json.loads,p.read_text().splitlines())}
    windows = {(d,c):(b,oi) for d,c,b,oi in map(json.loads,(adaptive/'data.jsonl').read_text().splitlines())}
    full = {(t,c):v for t,c,v in map(json.loads,Path('interest.jsonl').read_text().splitlines())}
    us = {t:(prev,spy,qqq) for t,_,_,prev,spy,qqq in map(json.loads,Path('external.jsonl').read_text().splitlines())}
    quotes = json.loads(Path('chart_crypto_dominance.json').read_text())['data']['quotes']
    dom = {int(datetime.fromisoformat(r['timestamp'].replace('Z','+00:00')).timestamp()):r['btcDominance']
           for r in quotes}
    assert len(dom)==len(quotes)
    with (adaptive/'entries.csv').open() as src, open('features.jsonl','w') as dst:
        for r in csv.DictReader(src):
            if r['rule']!='trend':
                continue
            key = r['day'],r['coin']
            t = int(r['time'])
            local = datetime.fromtimestamp(t,ZoneInfo('America/New_York'))
            assert local.strftime('%Y-%m-%d %H:%M:%S')==key[0]+' 08:46:00'
            prev,spy,qqq = us[t-60]
            assert prev<key[0]
            midnight = t//86400*86400
            dt = midnight-2*86400
            assert dt+2*86400<=t-60
            past = [v for v in rates[key] if v[0]<t-960]
            ft,_,rate,_ = max(past)
            assert 0<t-960-ft<=28800
            b,oi = windows[key]
            assert oi.get(str(t-360))==full[t,key[1]].get(str(t-360))
            oi = full[t,key[1]]
            row = dict(day=key[0],coin=key[1],t=t,period=r['period'],side=int(r['direction']),
                       closes=[v[3] for v in b[19:64]],volumes=[v[4] for v in b[34:64]],
                       oi=[oi.get(str(t-60*k)) for k in (21,6)],ft=ft,rate=rate,
                       dt=dt,dominance=[dom[dt-86400],dom[dt]],session=prev,spy=spy,qqq=qqq)
            print(json.dumps(row,separators=(',',':')),file=dst)
    with (adaptive/'ledger.csv').open() as src, open('outcomes.csv','w',newline='') as dst:
        w = csv.DictWriter(dst,fieldnames='day coin direction mode net stress'.split(),
                           extrasaction='ignore',lineterminator='\n')
        w.writeheader()
        w.writerows(r for r in csv.DictReader(src) if r['rule']=='trend')


if __name__=='__main__':
    prepare(*map(Path,sys.argv[1:]))
