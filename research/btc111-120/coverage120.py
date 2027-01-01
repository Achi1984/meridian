"""Measure nonempty quarter hours in the cached public files. No trading features."""
import csv,gzip
from datetime import datetime,timezone
from hashlib import sha256
from pathlib import Path
from collections import Counter

def coverage():
    root=Path('../btc101-110')
    for line in (root/'pins.txt').read_text().splitlines():
        digest,name=line.split()
        path=root/name
        if sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError(name)
        start=int(datetime.fromisoformat(path.stem).replace(tzinfo=timezone.utc).timestamp())*1000000
        counts=Counter()
        with gzip.open(path,'rt') as f:
            for r in csv.DictReader(f):
                t=int(r['timestamp'])-start
                seen=int(r['local_timestamp'])-start
                if 0<=t<14400000000 and 0<=seen<14400000000:
                    if r['symbol']!='BTCUSDT' or r['exchange']!='binance-futures':
                        raise ValueError(name)
                    counts[t//900000000]+=1
        yield path.stem,len(counts),sum(counts.values())

if __name__=='__main__':
    with open('coverage.csv','w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['day','nonempty_quarters','reports'])
        w.writerows(coverage())
