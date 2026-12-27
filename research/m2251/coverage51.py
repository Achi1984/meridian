"""Private source coverage only. No summation across accounts."""
from collections import Counter
import csv
from datetime import datetime,timezone
import math
from pathlib import Path
import sys


def classify(row):
    if row['Datenstand UTC']:
        t=datetime.fromisoformat(row['Datenstand UTC'])
        if t.tzinfo is None or t>=datetime(2026,12,31,23,tzinfo=timezone.utc):
            raise ValueError('locked')
    block=int(row['Gruppe'].split()[0])
    if block in (1,2,5):
        return 'journal scope'
    def amount(k):
        x=row[k]
        if x:
            if not math.isfinite(float(x.replace(',','.'))):
                raise ValueError(k)
            return True
        return False
    cost=amount('Kosten laut Quelle')
    funding=amount('Funding laut Quelle')
    return {(True,True):'both',(True,False):'cost only',(False,True):'funding only',(False,False):'neither'}[cost,funding]


def run(path):
    with path.open(encoding='utf-8-sig') as f:
        rows=list(csv.DictReader(f,delimiter=';'))
    if len(rows)!=65 or len({(r['Gruppe'],r['Konto']) for r in rows})!=65:
        raise ValueError('inventory')
    return Counter(map(classify,rows))


if __name__=='__main__':
    print(run(Path(sys.argv[1])))
