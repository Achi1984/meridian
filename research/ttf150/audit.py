"""Reconcile published trades and curves, no external data required."""
from pathlib import Path
import math, json, csv, hashlib
from collections import Counter
from datetime import date,timedelta


def main():
    report = json.loads(Path('results.json').read_text())
    for name,digest in report['digests'].items():
        if hashlib.sha256(Path(name).read_bytes()).hexdigest()!=digest:
            raise ValueError(name)
    with open('daily.csv') as f:
        daily = list(csv.DictReader(f))
    with open('ledger.csv') as f:
        rows = list(csv.DictReader(f))
    if len(daily)!=1826:
        raise ValueError('calendar')
    by_day = Counter()
    count = 0
    with open('legs.csv') as f:
        for leg in csv.DictReader(f):
            a,b,p,x,c,fees,net = [float(leg[k]) for k in ('before','after','previous','execution','close','fees','net')]
            value = b*c-a*p+(a-b)*x-fees
            if abs(value-net)>1e-8:
                raise ValueError(leg)
            by_day[leg['date']] += value
            count += 1
    v = 1000.
    for j,(r,d) in enumerate(zip(rows,daily,strict=True)):
        day = str(date(2022,1,1)+timedelta(days=j))
        v += by_day[day]
        if r['day']!=day or d['day']!=day or abs(v-float(r['equity']))>1e-7 or abs(v-float(d['ttf95']))>1e-6:
            raise ValueError(day)
    print(count,'legs verified')
    for mode,r in report['7bp_lag0'].items():
        values = [1000.]+[float(x[mode]) for x in daily]
        dd = min(v/max(values[:j+1])-1 for j,v in enumerate(values))
        if round(100*dd,3)!=r['dd'] or round(values[-1],2)!=r['end']:
            raise ValueError(mode)
        yearly = {}
        last = 1000.
        for day in daily:
            if day['day'].endswith('12-31'):
                yearly[day['day'][:4]] = float(day[mode])/last
                last = float(day[mode])
        print(mode,'2023–25',round(100*(math.prod(yearly[y] for y in ('2023','2024','2025'))-1),3),
              'remove one year', {y:round(values[-1]/change,2) for y,change in yearly.items()})
        peak = next(float(d[mode]) for d in daily if d['day']=='2025-08-13')
        low = next(float(d[mode]) for d in daily if d['day']=='2026-11-14')
        print('same dates',round(100*(low/peak-1),3))


if __name__=='__main__':
    main()
