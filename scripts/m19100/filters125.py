"""M19.121–123, offline. Signal time t uses only bars ending no later than t."""
import csv
import math
from pathlib import Path
import sys

import numpy as np
from history import guard
from regime120 import COINS, Q, START, END, features, write
from weeks import NAMES, prepare, account, summarize, top5, weekly

START_2026 = 1767225600000
RULES = ('base', 'M19.121', 'M19.122', 'M19.123')


def flags(btc, eth, alts, algo, prev_btc, prev_eth, h_btc, h_eth):
    """Decimal changes. The two previous 24h changes end one hour before t."""
    values = (btc, eth, *alts, algo, prev_btc, prev_eth, h_btc, h_eth)
    if len(alts) != 4 or any(type(v) not in (int,float) or not math.isfinite(v) for v in values):
        raise ValueError('invalid changes')
    breadth = sum(x > 0 for x in alts) >= 3
    weak = sum((btc > 0, eth > 0, breadth)) < 2
    return weak, weak and algo > max(btc,eth), prev_btc+prev_eth < 0 and min(h_btc,h_eth) > 0


def inputs(tables, ts):
    guard(ts)
    if type(ts) is not int or ts%Q or ts<START+101*Q or ts>=END:
        raise ValueError('history coverage')
    k = (ts-START)//Q - 1
    def change(sym, n=96, lag=0):
        price = float(tables[sym][k-lag])
        old = float(tables[sym][k-lag-n])
        if not (0 < price < math.inf and 0 < old < math.inf):
            raise ValueError('invalid close')
        return price/old-1
    return (change('BTC'),change('ETH'),[change(sym) for sym in COINS[2:]],change('ALGO'),
            change('BTC',96,4),change('ETH',96,4),change('BTC',4),change('ETH',4))


def cases(root=Path('/tmp')):
    guard(END)
    root = Path(root)
    tables = {}
    for symbol in (*COINS,'ALGO'):
        folder = 'm195transfer' if symbol in COINS[2:] else 'm193'
        with np.load(root/folder/f'{symbol}_perp.npz',allow_pickle=False) as data:
            t = data['time']
            guard(int(t.max())+Q)
            if not np.array_equal(t,np.arange(START,END,Q)) or data['close'].shape != t.shape:
                raise ValueError(f'{symbol} gaps')
            tables[symbol] = data['close']
    with (root/'m198out/signals.csv').open(encoding='utf-8-sig') as source:
        times = [int(x['signal']) for x in csv.DictReader(source)]
    guard(max(times))
    if times != sorted(set(times)) or len(times)!=123:
        raise ValueError('signal archive')
    result = {}
    for t in times:
        if START<=t<END:
            result[t] = inputs(tables,t)
            if flags(*result[t])[0] == features(tables,t)['two_of_three']:
                raise ValueError('M19.117 inverse mismatch')
    if len(result)!=85:
        raise ValueError('incomplete coverage')
    return result


def passed(row, ref):
    return bool(row['own'] is not None and row['own']>max(0,ref['own'])
                and row['common']>0 and row['dd_pct']<=ref['dd_pct']
                and row['total']>=.9*ref['total'])


def run(root=Path('/tmp')):
    root = Path(root)
    inputs_by_time = cases(root)
    decisions = {t:(True,*flags(*args)) for t,args in inputs_by_time.items()}
    items = prepare(root/'m198out',root/'m194/ALGO_bars.json',root/'m195/paths')
    with Path(__file__).with_name('regime120.csv').open() as source:
        frozen = {(r['period'],int(r['bp']),r['model']):r for r in csv.DictReader(source)
                  if r['rule']=='base'}
    out = []
    for period,start in [('2024-26',START),('2026',START_2026)]:
        for bp in (7,14):
            for name in NAMES:
                part = [r for r in items[name] if start<=r[0]<END]
                base = account(part,bp,1.)[0]
                groups = weekly(base)
                excluded = top5(groups)
                ref = summarize(base,excluded)
                prior = frozen[period,bp,name]
                for field,field0 in [('total','net'),('dd_pct','closed_dd_pct'),('own','own_ex5')]:
                    if round(ref[field],6)!=float(prior[field0]):
                        raise ValueError('M19.117 baseline mismatch')
                for i,rule in enumerate(RULES):
                    kept = [r for r in part if decisions[r[0]][i]]
                    trades = account(kept,bp,1.)[0] if kept else []
                    s = summarize(trades,excluded)
                    pnl = weekly(trades)
                    shared = [k for k,v in pnl.items() if v<0 and groups.get(k,0)<0]
                    out.append(dict(period=period,bp=bp,model=name,rule=rule,
                                    signals=len(part),selected=len(kept),trades=s['n'],weeks=s['weeks'],
                                    net=s['total'],closed_dd_pct=s['dd_pct'],own_ex5=s['own'],base_ex5=s['common'],
                                    loss_weeks=sum(v<0 for v in pnl.values()),shared_loss_weeks=len(shared),
                                    shared_loss_net=sum(pnl[k] for k in shared),passes=passed(s,ref)))
    return out


if __name__=='__main__':
    write(run(Path(sys.argv[1]) if len(sys.argv)>1 else Path('/tmp')),'filters125.csv')
