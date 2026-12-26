"""M19.134–135 independent selection and weekly audit, 2026 at 14 bp."""
from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
import math
import sys
import unittest

import numpy as np
from filters125 import cases
from history import guard, M
from weeks import prepare
from switch130 import simulate
from short125 import streams

Q = 15*M
DAY = 96*Q
BEGIN = 1767225600000
END = 1797811200000
OTHERS = ('ADA','DOGE','ETH','SOL','XRP')


def read(root):
    guard(END)
    tables = {}
    for symbol in ('ALGO',*OTHERS):
        folder = 'm193' if symbol in ('ALGO','ETH') else 'm195transfer'
        with np.load(root/folder/f'{symbol}_perp.npz',allow_pickle=False) as data:
            grid = data['time']
            guard(int(grid.max())+Q)
            if np.any(np.diff(grid)!=Q):
                raise ValueError('gap')
            fields = ('volume','buy') if symbol=='ALGO' else ('close',)
            tables[symbol] = {int(ts):tuple(map(float,items)) for ts,*items
                              in zip(grid,*(data[field] for field in fields))
                              if BEGIN-9*Q <= ts < END}
    return tables


def flags(panel,t):
    guard(t)
    if t%Q:
        raise ValueError('signal time')
    def flow(end):
        rows = [panel['ALGO'][end-i*Q] for i in range(1,5)]
        if any(not (0<=b<=v<math.inf) for v,b in rows):
            raise ValueError('volume')
        volume,bought = map(math.fsum,zip(*rows))
        if not volume:
            raise ValueError('no trades')
        return volume-bought,bought/volume
    def breadth(end):
        count = 0
        for sym in OTHERS:
            old,now = panel[sym][end-5*Q][0],panel[sym][end-Q][0]
            if not (0<old<math.inf and 0<now<math.inf):
                raise ValueError('close')
            count += int(now>old)
        return count
    old_sell,old_share = flow(t-4*Q)
    new_sell,new_share = flow(t)
    return (old_share<.50 and new_sell<old_sell and new_share>old_share,
            breadth(t)>=3 and breadth(t)>breadth(t-4*Q))


class TestCausal(unittest.TestCase):
    def test_future_changes(self):
        t = BEGIN
        panel = {'ALGO':{t-i*Q:(10,3 if i>4 else 6) for i in range(1,9)}}
        for sym in OTHERS:
            panel[sym] = {t-i*Q:(10 if i>1 else 12,) for i in (9,5,1)}
        self.assertEqual(flags(panel,t),(True,True))
        for series in panel.values():
            series[t] = series[t+Q] = (float('nan'),float('nan'))
        self.assertEqual(flags(panel,t),(True,True))


def run(root):
    guard(END)
    panel = read(root)
    features = cases(root)
    data = prepare(root/'m198out',root/'m194/ALGO_bars.json',root/'m195/paths')['Adaptive']
    short = [r for r in streams(root)['Short'] if BEGIN<=r[0]<END]
    selected = {'recovery':[],'131':[],'133':[]}
    for t,x,_,exit_ms,units in data:
        if not BEGIN<=t<END:
            continue
        prev_btc,prev_eth,btc,eth = features[t][-4:]
        if not (prev_btc+prev_eth<0 and btc>0 and eth>0):
            continue
        row = (t+5*M,exit_ms,units[7]/x,units[14]/x,x,True)
        selected['recovery'].append(row)
        for key,passed in zip(('131','133'),flags(panel,t)):
            if passed:
                selected[key].append(row)
    # Both modes are phase-independent. This placeholder is ignored by the allocator.
    phases = {ts:'sideways' for ts in range(BEGIN,END,DAY)}
    print('filter,mode,eligible,longs,total_trades,weeks,net,own_ex5')
    for key,rows in selected.items():
        for mode in ('recovery','equal_recovery'):
            trades,audit = simulate(rows,short if mode=='equal_recovery' else [],phases,14,mode)
            weeks = defaultdict(Decimal)
            for ts,pnl in trades:
                guard(ts)
                weeks[datetime.fromtimestamp(ts//1000,timezone.utc).strftime('%G-%V')] += Decimal(str(pnl))
            values = sorted(weeks.values())
            rest = round(sum(values[:-5]),6) if len(values)>5 else None
            print(key,mode,len(rows),sum(row['side']=='long' for row in audit),len(trades),
                  len(values),round(sum(values),6),rest,sep=',')


if __name__ == '__main__':
    run(Path(sys.argv[1]) if len(sys.argv)>1 else Path('/tmp'))
