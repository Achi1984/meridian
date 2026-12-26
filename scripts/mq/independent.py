"""MQ05: second implementation, stdlib only. No raw-market validation."""
import csv
from collections import defaultdict
from decimal import Decimal
from execution import gate

def verify(src):
    gate()
    cells=defaultdict(lambda:defaultdict(Decimal))
    with (src/'sums.csv').open() as stream:
        for row in csv.DictReader(stream):
            if not '2021-11-29'<=row['week']<='2026-11-30':
                raise ValueError('calendar')
            for k,v in row.items():
                if '_' in k and k[-1] in 'AGU':
                    cells[row['b'],k[0],str(2 if '2' in k else 1),k[-1]][row['week']]+=Decimal(v)
    seen=set()
    with open('out/accounts.csv') as stream:
        for r in csv.DictReader(stream):
            key=tuple(r[i] for i in ('period','side','cost','rule'))
            values=sorted(cells[key].values(),reverse=True)
            for column,total in [('net',sum(values)),('no5',sum(values)-sum(max(v,0) for v in values[:5]))]:
                if abs(Decimal(r[column])-total)>Decimal('0.000001'):
                    raise ValueError((key,column))
            seen.add(key)
    if len(seen)!=24 or set(cells)!=seen:
        raise ValueError('incomplete')
