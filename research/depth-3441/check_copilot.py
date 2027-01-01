"""Use reference.py from #3444 eef40318d0e2c6614e0f90be59143670b028ca6b on PYTHONPATH."""
from math import fsum
import pandas as pd
from reference import leave_best_three_after_cost_stress


def check():
    data = pd.read_csv("exits.csv")
    trades = [dict(trade_id=r.source, gross_pnl=r.gross,
                   fees=r.entry_fee+r.exit_fee, slippage=0.,
                   funding_pnl=-r.funding_paid)
              for r in data[data.strategy_id=='algo-120/V12.61'].itertuples()]
    ranked = leave_best_three_after_cost_stress(trades)['ranked']
    total = fsum(r['stressed_net_pnl'] for r in ranked if not r['omitted'])
    expected = pd.read_csv('algo.csv').double_cost.nsmallest(6).sum()
    if len(ranked)!=9 or not abs(total-expected)<1e-8:
        raise ValueError('Different results')
    print(total)


if __name__ == '__main__':
    check()
