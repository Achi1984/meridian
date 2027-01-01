"""QT276–279. Cross-check all decision times, foregone trades and account sums."""
import csv
from decimal import Decimal
from math import isclose
from pathlib import Path
from wallet import run, write

ROOT=Path('../btc71-80')


def read(path):
    with open(path,newline='') as stream:
        return list(csv.DictReader(stream))


def require(ok):
    if not ok:
        raise ValueError('reconciliation failed')


def post():
    start,end=Decimal('127.40'),Decimal('4911.28')
    trades=sum(map(Decimal,'-25.46 -69.05 341.91 580.01 773.26 1110.94 1420.97'.split()))
    print('Claim, listed, residual:',end-start,trades,end-start-trades)
    require(end-start-trades==Decimal('651.30'))


def audit():
    run(ROOT/'legs.csv')
    observed=[(r['date'],r['side']) for r in read(ROOT/'events.csv') if r['reason']=='observed']
    tape=read('tape.csv')
    references={(r['basket'],r['lev'],r['bp']):float(r['account_pct'])
                for r in read(ROOT/'results80.csv') if r['side']=='0'}
    rows=read('accounts.csv')
    require(len(rows)==len(references)==18 and len(tape)==len(observed)*18)
    for r in rows:
        key=tuple(r[k] for k in ('group','lev','bp'))
        trials=[a for a in tape if tuple(a[k] for k in ('group','lev','bp'))==key]
        require([(a['date'],a['side']) for a in trials]==observed)
        require(isclose(float(r['fixed_usdt']),1000+10*references.pop(key),abs_tol=1e-6))
        nav=1000.
        for a in trials:
            w=float(a['weight'])
            require(0<=w<=.01 and (w>0)==(a['reason']=='take'))
            require(isclose(float(a['margin']),w*nav,abs_tol=1e-7))
            nav*=1+w*float(a['margin_return'])
            require(isclose(nav,float(a['equity']),abs_tol=1e-6))
        require(isclose(nav,float(r['end_usdt']),abs_tol=1e-6))
    write('taken.csv',[a for a in tape if a['reason']=='take'])
    print(len(tape),'decisions reconciled')
    post()


if __name__=='__main__':
    audit()
