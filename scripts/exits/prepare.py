"""Run with the path to scripts/flow from #2295 after running its report.py."""
import csv, json, hashlib, sys
from pathlib import Path

root = Path(sys.argv[1])
ledger = root/'ledger.csv'
assert hashlib.sha256(ledger.read_bytes()).hexdigest() == '158b0c4cc874a20862fe04abd91cc36d29ba9ca23ea8f50ec46f10c2bf7979b2'
samples = {(r['day'], r['coin']):r for p in root.glob('sample*.jsonl') for r in map(json.loads,p.open())}
with open('entries.csv','w',newline='') as f:
    w = csv.writer(f,lineterminator='\n')
    w.writerow('day coin period rule direction time entry p15 p60 p240 funding_time funding_paid net'.split())
    for r in csv.DictReader(ledger.open()):
        trend = r['side']=='1' and r['news']=='release'
        fade = r['side']=='-1' and 'all3' in r['groups'].split('|')
        if r['minutes']!='240' or not (trend or fade):
            continue
        s = samples[r['day'], r['coin']]
        t = s['t']+960
        ft, = [b[0] for b in s['funding'] if t < b[0] <= t+14400]
        w.writerow([r['day'],r['coin'],r['period'],'trend' if trend else 'fade',
                    r['direction'],t,*s['px'][1:5],ft,r['funding_paid'],r['net']])
