"""QT298–300. Independently rebuild balance and skipped-decision counts."""
import csv
from math import isclose
from pathlib import Path


def read(path):
    with open(path) as f:
        return list(csv.DictReader(f))


def verify(root):
    controls={int(r['bp']):r for r in read(root/'comparison.csv')
              if r['year']=='2026' and r['side']=='0'}
    rows=read('tape.csv')
    totals=read('summary.csv')
    if len(rows)!=222 or len(totals)!=6:
        raise ValueError('incomplete')
    for s in totals:
        key=s['arm']
        x=[r for r in rows if r['arm']==key and r['bp']==s['bp']]
        if len(set(r['date'] for r in x))!=37:
            raise ValueError('incomplete calendar')
        nav=1000.
        for r in x:
            w=float(r['weight'])
            if not (0<=w<=.01 and (w>0)==(r['reason']=='take')):
                raise ValueError('bad allocation')
            if not isclose(float(r['notional']),3*w*nav,abs_tol=1e-7):
                raise ValueError('notional')
            nav*=1+w*float(r['margin_return'])
            if not isclose(nav,float(r['equity']),abs_tol=1e-6):
                raise ValueError('equity')
        fixed=1000+10*float(controls[int(s['bp'])][key])
        if not (isclose(fixed,float(s['fixed_usdt']),abs_tol=1e-6)
                and isclose(nav,float(s['end_usdt']),abs_tol=1e-6)):
            raise ValueError('summary')
    print('222 decisions and 6 balances reconciled')


if __name__=='__main__':
    verify(Path('../btc81-90'))
