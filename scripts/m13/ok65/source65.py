"""Validate historical quote archives against the frozen OKX manifest."""
import gzip,json,csv
from pathlib import Path
HERE=Path(__file__).resolve().parent

def paths():
    ref=HERE.parent/'ok60'
    hashes={n:h for h,n in (s.split() for s in (ref/'archives.sha256').read_text().splitlines())}
    with (ref/'events.csv').open() as f:
        todo={r['inst']:r['day'] for r in csv.DictReader(f) if r['reason']=='proxy'}
    for i in range(4):
        with gzip.open(HERE/f'q{i}.gz') as f:
            for r in map(json.loads,f):
                if todo.pop(r['inst'])!=r['day'] or r['day']>'2026-11-25' or r['errors']:
                    raise ValueError(r['inst'])
                for u,h in r['sources'].items():
                    if hashes[u.split('/')[-1].split('?')[0]]!=h: raise ValueError(u)
                yield r
    if todo: raise ValueError('incomplete')
if __name__=='__main__':
    with (HERE/'previous.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['inst','close'])
        for r in paths():
            if r['offset']['0']>0:
                if r['bars']['-1'][3]<=0: raise ValueError(r['inst'])
                w.writerow([r['inst'],r['bars']['-1'][2]])
