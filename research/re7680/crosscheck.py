"""Optional independent checks with the PR reference modules on PYTHONPATH."""
from pathlib import Path
import numpy as np
import experiment as e
import cash
import risk

counts = dict(weights=0,cash=0)
original_interest, original_weight = e.interest,e.weight


def check_weight(a,b):
    v = original_weight(a,b)
    if abs(v-risk.weight(a.tolist(),b.tolist()))>1e-10:
        raise ValueError('risk mismatch')
    counts['weights'] += 1
    return v


def check_cash(balance,rate,days):
    v = original_interest(balance,rate,days)
    if abs(v-cash.interest(max(balance,0.),rate,days))>1e-10:
        raise ValueError('cash mismatch')
    counts['cash'] += 1
    return v


if __name__=='__main__':
    files = [Path(k+'.csv') for k in ('results','ranking','weights')]
    before = [f.read_bytes() for f in files]
    e.weight,e.interest = check_weight,check_cash
    e.run()
    if before!=[f.read_bytes() for f in files]:
        raise ValueError('output drift')
    print(counts)
