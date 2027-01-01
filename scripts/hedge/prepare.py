"""Rebuild inputs from the archived #2307 ledger and eight daily files."""
import csv
import hashlib
from datetime import date, timedelta
from pathlib import Path
import sys


def prepare(root):
    prices = {}
    for line in (root/'archives.sha256').read_text().splitlines():
        digest, name = line.split()
        assert hashlib.sha256((root/name).read_bytes()).hexdigest() == digest
        with (root/name).open() as f:
            for coin, day, o, close, _ in csv.reader(f):
                if day != 'missing':
                    prices[coin, date.fromisoformat(day)] = float(close)/float(o)-1
    with (root/'ledger.csv').open() as f, open('signals.csv','w') as out:
        writer = csv.writer(out,lineterminator='\n')
        writer.writerow('day block weak selected hours net d8 d7 d6 d5 d4 d3 d2'.split())
        for r in csv.DictReader(f):
            if r['sample']=='matched' and r['mode']=='eth':
                days = [date.fromisoformat(r['day'])-timedelta(days=i) for i in range(8,1,-1)]
                writer.writerow([r[k] for k in ('day','block','weak','selected','hours','net')]+
                                [(prices['ETHUSDT',d]-prices[r['weak'],d])/2 for d in days])


if __name__ == '__main__':
    prepare(Path(sys.argv[1]))
