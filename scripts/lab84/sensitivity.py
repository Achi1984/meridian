"""Remove the best UTC entry day separately per universe and fixed duration."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
import zipfile

from research84 import ARCHIVE, WATCH, SPLIT, BARS, common, settle, validate


def sensitivity(path):
    if sha256(Path(path).read_bytes()).hexdigest()!=ARCHIVE:
        raise ValueError('archive mismatch')
    daily = {(group,d):Counter() for group in ('46 Märkte','Fünf Coins') for d in BARS}
    with zipfile.ZipFile(path) as z:
        for entry in json.loads(z.read('alt-results/results.json'))['coverage']:
            if entry['status']!='ok':
                continue
            coin=entry['coin']
            raw=json.loads(z.read('alt-results/'+coin+'.json'))
            bars=raw['bars']
            rates={int(k):v for k,v in raw['rates'].items()}
            validate(bars,rates)
            for i in common(bars,SPLIT,len(bars)):
                day=bars[i]['time']//86400000
                for d in BARS:
                    pnl=settle(bars,rates,i,i+d)['stress']
                    daily['46 Märkte',d][day]+=pnl
                    if coin in WATCH:
                        daily['Fünf Coins',d][day]+=pnl
    for (group,d),days in daily.items():
        total=sum(days.values())
        print(f'| {group} | {d*15} | {total:.2f} | {total-max(days.values()):.2f} |')


if __name__=='__main__':
    sensitivity(sys.argv[1])
