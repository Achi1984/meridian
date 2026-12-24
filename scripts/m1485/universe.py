import csv
from collections import defaultdict
from datetime import date,timedelta
from pathlib import Path
import sys
D=timedelta(days=1)
END=date(2026,12,1)
AGES=(7,14,30,60,90,180,365)

def load(root):
    sys.path.insert(0,str(root.resolve()))
    from select30 import EXCLUDED
    prices=defaultdict(dict)
    gaps=defaultdict(list)
    for i in range(8):
        with (root/f'days{i}.csv').open() as f:
            for row in csv.reader(f):
                c,d,o=row[:3]
                if d=='missing':
                    gaps[c].append(o[-11:-4])
                    continue
                day=date.fromisoformat(d)
                if day>=END or day in prices[c]:
                    raise ValueError((c,d))
                prices[c][day]=tuple(map(float,row[2:5]))
    for c,a in sorted(prices.items()):
        first=min(a)
        if c[:-4] in EXCLUDED or first<=date(2021,10,1) or any(m<str(first)[:7] for m in gaps[c]):
            continue
        for age in AGES:
            d=first+age*D
            if date(2021,12,1)<=d and d+5*D<END:
                yield c,d,age,a,prices['BTCUSDT']

if __name__=='__main__':
    with open('late.csv','w') as f:
        out=csv.writer(f,lineterminator='\n')
        out.writerow(['coin','day','age'])
        for c,d,age,a,_ in load(Path(sys.argv[1])):
            if age>90 and all(d+i*D in a for i in range(-age,6)):
                out.writerow([c,d,age])
