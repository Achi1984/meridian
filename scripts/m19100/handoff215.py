"""Portable cash-flow extracts for the subsequent independent replay."""
from pathlib import Path
import csv,json,sys
from history import guard
from portfolio120 import write
from weeks import summarize

def export(root):
    guard()
    for v,p,bp,a,r,ha,hr in json.loads((root/'controls205.json').read_text()):
        if p not in ('2022-23','2024-26'):
            continue
        rows=[]
        for label,book in zip(('algo','183','algo_half','183_half'),(a,r,ha,hr)):
            for t,pnl in book:
                guard(t)
                rows.append(dict(base=label,exit_ms=t,pnl=pnl))
        write(f'flows_{v}_{bp}_215.csv',rows)
    with open('carrytrades220.csv') as f:
        trades=list(csv.DictReader(f))
    for coin in ('BTC','ETH'):
        rows=[]
        for r in trades:
            if r['symbol']==coin and r['rule']!='calendar':
                guard(int(r['exit_ms']))
                rows.append({k:r[k] for k in ('era','bp','entry_ms','exit_ms','net')})
        write(f'flows_{coin}_220.csv',rows)

if __name__=='__main__':
    export(Path(sys.argv[1]))
