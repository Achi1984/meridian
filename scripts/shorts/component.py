"""Reproduce the original 7-day short leg in #2305, separately from the top 30."""
import csv
import hashlib
from pathlib import Path
import sys
from datetime import date
from statistics import mean

folder = Path(sys.argv[1])
sys.path.insert(0,str(folder))
import study as old

assert hashlib.sha256((folder/'ledger.csv').read_bytes()).hexdigest()=='1ddf599db1b174528c2514646165497c17b58ba49999b37d743319ee9cbe53c7'
import os
os.chdir(folder)
data = old.load()
with open('ledger.csv') as f:
    rows = [r for r in csv.DictReader(f) if r['rule']=='rotation' and r['block'] in ('early','late')
            and r['mode']=='equal' and r['h']=='168']
with open(Path(__file__).resolve().with_name('component.csv'),'w') as f:
    w = csv.writer(f,lineterminator='\n')
    w.writerow(['block','shorts','n','original500','net1000','dd1000','double','ex5','combined'])
    for block in ('early','late'):
        for name in ('BTC','ETH','SOL','XRP','ETH+SOL+XRP','all'):
            selected = [r for r in rows if r['block']==block and (name=='all' or r['short'] in name.split('+'))]
            net,stress,paths = [],[],[]
            for r in selected:
                t = (date.fromisoformat(r['day'])-old.EPOCH).days*24
                leg = old.leg(data,t,r['short'],-1,168)
                paths.append([1000*(g-k-p) for g,k,p in leg])
                net.append(paths[-1][-1])
                assert abs(net[-1]-2*float(r['short_net']))<1e-7
                stress.append(net[-1]-1000*leg[-1][1])
            values = [sum(net)/2,mean(net),old.drawdown(paths),mean(stress),
                      mean(sorted(net)[:-5]),mean(sorted(stress)[:-5])]
            w.writerow([block,name,len(net)]+[f'{x:.8f}' for x in values])
