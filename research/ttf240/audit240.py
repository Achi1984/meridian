"""Offline reconciliation of signals and journals."""
import csv,json,hashlib,math
from pathlib import Path
from datetime import date,timedelta


def audit():
    report = json.loads(Path('results.json').read_text())
    for name,digest in report['hashes'].items():
        if hashlib.sha256(Path(name).read_bytes()).hexdigest()!=digest:
            raise ValueError(name)
    with open('weekly.csv') as f:
        weeks = list(csv.DictReader(f))
    with open('daily.csv') as f:
        days = list(csv.DictReader(f))
    if len(weeks)!=261 or len(days)!=1826:
        raise ValueError('calendar')
    age = 0
    for j,w in enumerate(weeks):
        age = age+1 if w['new_status'] else 0
        if w['day']!=str(date(2022,1,3)+timedelta(weeks=j)) or int(w['age'])!=age:
            raise ValueError('age')
        if w['new_status']=='eligible':
            if abs(float(w['anchor'])/float(w['cmc'])-1)>.1 or float(w['score'])<=0:
                raise ValueError('leader')
    if sum(w['winner']=='1' for w in weeks if w['changed']=='1')!=report['diagnostic']['wins']:
        raise ValueError('winner')
    for m,r in report['7bp_lag0'].items():
        factors = sorted([1+float(w[m+'_ret']) for w in weeks],reverse=True)
        if round(1000*math.prod(factors),2)!=r['end'] or round(1000*math.prod(factors[3:]),2)!=r['without_top3']:
            raise ValueError(m)
        high,dd = 1000.,0.
        for j,row in enumerate(days):
            if row['date']!=str(date(2022,1,1)+timedelta(days=j)):
                raise ValueError('day')
            v = float(row[m])
            high = max(high,v)
            dd = min(dd,v/high-1)
        if round(dd*100,3)!=r['dd'] or round(v,2)!=r['end']:
            raise ValueError(m)
    print('OK')


if __name__=='__main__':
    audit()
