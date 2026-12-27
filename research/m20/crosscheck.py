"""Cross-check #2926 and #2927, no live inputs."""
import csv
import sys
from itertools import product, accumulate
from collections import defaultdict
from pathlib import Path
import audit, portfolio, claude_ref, copilot_ref


def run(folder):
    for case in product((-10,0,10),(0,100,2000),(-2,0,2),(7,14)):
        if audit.net(*case)!=copilot_ref.net(*case):
            raise ValueError(case)
    for (era,bp),capital in product(portfolio.HASH,portfolio.CAPITAL):
        result = portfolio.replay(folder,era,bp,capital)
        exits = defaultdict(float)
        with (Path(folder)/f'flows_{era}_{bp}_215.csv').open() as f:
            for r in csv.DictReader(f):
                if r['base'] in ('algo_half','183_half'):
                    exits[int(r['exit_ms'])] += float(r['pnl'])*capital/1000
        series = list(accumulate((exits[k] for k in sorted(exits)),initial=capital))
        dd = claude_ref.drawdown(series)
        if abs(dd-result['realized_dd'])>1e-10 or abs(dd-audit.drawdown(series))>1e-10:
            raise ValueError((era,bp,capital))
    print("54 cost cases and 8 realized drawdowns matched")


if __name__ == '__main__':
    run(sys.argv[1])
