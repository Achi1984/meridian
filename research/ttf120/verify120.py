"""Offline checks for published non-raw inputs and results."""
import csv, json, math, hashlib
from pathlib import Path
from datetime import date, timedelta


def verify():
    report = json.loads(Path('results.json').read_text())
    for name,digest in report['sha256'].items():
        if hashlib.sha256(Path(name).read_bytes()).hexdigest()!=digest:
            raise ValueError(name)
    with open('weekly.csv') as file:
        weekly = list(csv.DictReader(file))
    if len(weekly)!=261:
        raise ValueError('weeks')
    for j,row in enumerate(weekly):
        if date.fromisoformat(row['day'])!=date(2022,1,3)+timedelta(weeks=j):
            raise ValueError('calendar')
    for mode,r in report['7bp_lag0'].items():
        end = 1000*math.prod(1+float(w[mode]) for w in weekly)
        if round(end,2)!=r['end']:
            raise ValueError(mode)
    with open('buys.csv') as file:
        buys = list(csv.DictReader(file))
    for row in buys:
        value = float(row['qty'])*float(row['open'])*(1+int(row['bp'])/10000)
        if not math.isclose(value,float(row['cash']),rel_tol=1e-12):
            raise ValueError(row)
    with open('alerts.csv') as file:
        rows = list(csv.DictReader(file))
    if len(set((r['decision'],r['coin']) for r in rows))!=len(rows):
        raise ValueError('duplicate decision')
    print('OK',len(weekly),'weeks',len(rows),'observations',len(buys),'buys')


if __name__=='__main__':
    verify()
