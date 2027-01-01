"""Recompute account outcomes in units of contracts, iterating the marks."""
from intraday import panel, report, study
import numpy as np

inputs=panel()
dates,op,mark,fund=inputs
t,_=study(*inputs)
cases=0
for row in t.itertuples():
    a=op.index.get_loc(str(row.date)+' 00:00:00')+row.minutes//5+1
    b=a+864
    s=row.symbol
    units=row.lev/op[s].iloc[a]
    cash=1-row.lev*row.bp/10000
    fees=fund[s].to_numpy()
    marks=mark[s].to_numpy()
    hit=False
    for i in range(a,b+1):
        if i>a:
            cash-=units*row.side*fees[i]*marks[i,0]
        worst=marks[i,0 if i==b else (1 if row.side==1 else 2)]
        value=units*worst
        if cash+row.side*(value-row.lev)<=value*(.005+row.bp/10000):
            hit=True
            break
    sale=units*op[s].iloc[b]
    residual=cash+row.side*(sale-row.lev)-sale*row.bp/10000
    hit=hit or residual<=.005*sale
    net=-1 if hit else residual-1
    if abs(net-row.pnl)>1e-10 or hit!=row.hit:
        raise ValueError(row)
    cases+=1
print(cases,'legs matched')
