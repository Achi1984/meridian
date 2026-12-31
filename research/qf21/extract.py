"""Reproduce the four-column snapshot from the original TS41 archive."""
import csv, gzip, hashlib, sys
from pathlib import Path

def extract(src, dst):
    if hashlib.sha256(Path(src).read_bytes()).hexdigest() != '8a8e1e917321c2558b7930e84d673173280802de502360df5df65e962406e261':
        raise ValueError('wrong TS41 archive')
    with gzip.open(src,'rt') as f, open(dst,'w',newline='') as out:
        r = csv.DictReader(f)
        w = csv.writer(out,lineterminator='\n')
        cols = ['BTC','ETH','ALGO','WLD']
        w.writerow(['time',*cols])
        for row in r:
            w.writerow([row[''],*[row[c+'USDT'] for c in cols]])

if __name__ == '__main__':
    extract(sys.argv[1],Path(__file__).with_name('opens.csv'))
