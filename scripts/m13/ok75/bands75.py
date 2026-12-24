"""Trim raw depth history to the strictly previous snapshot for each possible buy."""
import gzip,json,csv
from book75 import prior
from collections import defaultdict

def run():
    wanted=defaultdict(set)
    with open('jobs.csv') as f:
        for r in csv.DictReader(f):
            if r['venue']=='Binance': wanted[r['coin'],r['day']].add(int(r['minute']))
    rows=[]
    for i in range(4):
        with gzip.open(f'books{i}.gz') as f:
            for r in map(json.loads,f):
                k=r['coin'],r['day']
                for j in sorted(wanted.pop(k)):
                    snap=prior(r,j)
                    rows.append([*k,j,*((j*60-snap[0],snap[1]) if snap else (None,None))])
    if wanted: raise ValueError('incomplete')
    with open('bands.csv','w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['coin','day','minute','age_sec','ask1'])
        w.writerows(sorted(rows))
if __name__=='__main__': run()
