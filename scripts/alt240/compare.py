"""Reproduce the 240m paired panel from artifact 17409008188."""
from collections import defaultdict
import csv
import hashlib
import json
from pathlib import Path
import sys
import zipfile

from study import ARCHIVE, signal, summary, validate
from exits import evaluate, MODES
from selector import select


def dataset(path):
    if hashlib.sha256(Path(path).read_bytes()).hexdigest() != ARCHIVE:
        raise ValueError('archive mismatch')
    rows = defaultdict(list)
    pending = defaultdict(int)
    with zipfile.ZipFile(path) as z:
        def read(name):
            return json.loads(z.read(name + '.json'))

        btc = read('archive/output/history')['bars']
        coverage = read('alt-results/results')['coverage']
        coins = sorted(x['coin'] for x in coverage if x['status'] == 'ok')
        for coin in coins:
            a = read('alt-results/' + coin)
            bars = a['bars']
            rates = {int(k):v for k,v in a['rates'].items()}
            validate(bars, rates)
            for start,end in ((100,4032),(4032,len(bars))):
                i = start
                while i < end:
                    if not signal(bars,i):
                        i += 1
                        continue
                    keep = select(bars,btc,i)
                    metrics = evaluate(bars,rates,i,i+16) if i+16 < end else None
                    for name in (coin,'TOTAL'):
                        for group in (('all','selected') if keep else ('all',)):
                            if metrics is None:
                                pending[name,group] += 1
                            else:
                                for mode,r in metrics.items():
                                    rows[name,group,mode,start].append(r)
                    i += 16
    for coin in coins+['TOTAL']:
        for group in ('all','selected'):
            for mode in MODES:
                r = summary(coin,240,mode,rows[coin,group,mode,100],
                            rows[coin,group,mode,4032],pending[coin,group])
                yield dict(sample=group,**r)


if __name__ == '__main__':
    data = list(dataset(sys.argv[1]))
    with Path(__file__).with_name('comparison.csv').open('w',newline='') as f:
        out = csv.DictWriter(f, fieldnames=list(data[0]), lineterminator='\n')
        out.writeheader()
        for row in data:
            out.writerow({k:f'{v:.4f}' if type(v)==float else v for k,v in row.items()})
