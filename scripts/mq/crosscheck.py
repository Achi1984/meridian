"""PYTHONPATH=../mq_reference python crosscheck.py"""
from pathlib import Path
import numpy as np
import pandas as pd
from reference import dsr
from execution import gate

gate()
base=Path('../m1821') if Path('../m1821').is_dir() else Path('input')
q=pd.read_csv(base/'sums.csv',parse_dates=['week'])
a=pd.read_csv('out/accounts.csv')
errors=[]
for (period,side,cost),data in a.groupby(['period','side','cost']):
    dates=pd.date_range(['2021-11-29','2024-01-01'][period],['2023-12-25','2026-11-30'][period],freq='7D')
    week=q.loc[q.b==period].groupby('week').sum()
    if not week.index.isin(dates).all():
        raise ValueError('calendar')
    w=week.reindex(dates,fill_value=0)[[side+('2' if cost==2 else '')+'_'+i for i in data.rule]]/1000
    var=(w.mean()/w.std()).var()
    for col,(_,row) in zip(w,data.iterrows()):
        for trials in [3,100]:
            errors.append(abs(dsr(w[col].tolist(),trials,var)-row['dsr'+str(trials)]))
if len(errors)!=48 or not np.isfinite(errors).all() or max(errors)>1e-9:
    raise ValueError('reference mismatch')
print(len(errors),max(errors))
