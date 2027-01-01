"""Restrict the frozen entries to the 96-hour sample before downloading new data."""
import csv,sys
from pathlib import Path
from collections import defaultdict


def prepare(root):
    def read(name):
        with (root/(name+'.csv')).open() as f:
            return list(csv.DictReader(f))
    valid={r['day'] for r in read('coverage') if r['h']=='96' and not r['reason']}
    direction={(r['day'],r['coin']):int(r['direction']) for r in read('features')}
    with open('entries.csv','w') as f:
        out=csv.writer(f,lineterminator='\n')
        out.writerow('day block coin distance reference pair_eth'.split())
        for r in read('signals'):
            d,c=r['day'],r['coin']
            if d not in valid or r['rank']=='0':
                continue
            a,b=-int(r['selected']),direction[d,c]
            if a or b:
                out.writerow([d,r['block'],c,r['distance'],a,b])


if __name__=='__main__':
    prepare(Path(sys.argv[1]))
