"""Supplementary exit opens for ALGO timestamp checks."""
import sys, csv
from concurrent.futures import ThreadPoolExecutor
from collect import ROOT, required, MIN, query


def boundaries():
    with (ROOT/'ts61/legs.csv').open() as f:
        return {int(r['model']):float(r['reference']) for r in csv.DictReader(f)
                if r['leg']=='exit' and r['strategy'].startswith('ALGO')}


if __name__=='__main__':
    times = sorted(t for t in boundaries() if ('ALGO',t) not in required())
    with ThreadPoolExecutor(max_workers=3) as pool:
        output = []
        for m,(asset,rows) in zip(times,pool.map(query,[('ALGO',t+MIN) for t in times])):
            r, = [r for r in rows if int(r[0])==m and r[-1]=='1']
            output.append([asset,*r[:6]])
    with open(sys.argv[1],'x',newline='') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['asset','ms','open','high','low','close','volume'])
        w.writerows(output)
