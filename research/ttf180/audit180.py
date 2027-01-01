"""Reconcile drawdown, recovery and return factors from published journals."""
import csv, json, hashlib, math
from pathlib import Path
from datetime import date,timedelta
from collections import Counter


def main():
    report = json.loads(Path('results.json').read_text())
    for name,digest in report['sha256'].items():
        if '/' not in name and hashlib.sha256(Path(name).read_bytes()).hexdigest()!=digest:
            raise ValueError(name)
    with open('daily.csv') as file:
        rows = list(csv.DictReader(file))
    with open('ttf135.csv') as file:
        detail = list(csv.DictReader(file))
    if len(rows)!=1826:
        raise ValueError('calendar')
    v = 1000.
    for j,(row,r) in enumerate(zip(rows,detail,strict=True)):
        day = str(date(2022,1,1)+timedelta(days=j))
        v += sum(float(r[k]) for k in ('BTC','ETH','SOL','XRP','ADA','BNB'))-float(r['cost'])
        if row['date']!=day or r['day']!=day or abs(v-float(row['original_base']))>1e-6:
            raise ValueError(day)
    for key in list(rows[0])[1:]:
        label,mode = key.split('_')
        result = report[label]['7bp_lag0'][mode]
        values = {r['date']:float(r[key]) for r in rows}
        high = 1000.
        dd = 0.
        for value in values.values():
            high = max(high,value)
            dd = min(dd,value/high-1)
        end = values['2026-12-31']
        without = end*values['2023-12-31']/values['2024-12-31']
        if (round(end,2),round(dd*100,3),round(without,2))!=(result['end'],result['dd'],result['without2024']):
            raise ValueError(key)
    for a,b in [('2024-03-31','2024-10-02'),('2024-10-02','2024-11-22')]:
        window = [r for r in detail if a<r['day']<=b]
        for col in ('phase','weekly_warning'):
            print(col,[(label,n,round(sum(float(r['net']) for r in window if r[col]==label),2))
                       for label,n in Counter(r[col] for r in window).items()])
        print(a,b,{k:round(sum(float(r[k]) for r in window),2)
                   for k in ('BTC','ETH','SOL','BNB','ADA','XRP','cost','net')})
    print('OK')


if __name__=='__main__':
    main()
