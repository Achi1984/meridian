"""M19.128. Re-evaluate the BTC/ETH recovery gate before market occupancy."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
from filters125 import flags, inputs, passed
from history import guard, M
from portfolio120 import simulate, RESET, PEERS, DAY
from regime120 import COINS, write
from transfer120 import signals, quotes, duration, PANELS, AUX, START, END, STEP, SYMBOLS
from weeks import summarize, top5, weekly

FIRST = START + 28*DAY
JAN25 = 1735689600000
PERIODS = (('2024-26', FIRST, END), ('2024', FIRST, JAN25),
           ('2025', JAN25, RESET), ('2024-25', FIRST, RESET),
           ('2026', RESET, END))


def tables(root):
    guard(END)
    result = {}
    for coin in (*COINS, 'ALGO'):
        folder = 'm195transfer' if coin in COINS[2:] else 'm193'
        with np.load(root/folder/f'{coin}_perp.npz', allow_pickle=False) as data:
            t = data['time']
            guard(int(t.max())+STEP)
            if not np.array_equal(t,np.arange(START,END,STEP)) or data['close'].shape != t.shape:
                raise ValueError('market grid')
            result[coin] = data['close']
    return result


def recovery(panel,t):
    # Reuse M19.123 and check independently with only BTC and ETH bars
    # ending at t-25h, t-1h, t. Never use the bar beginning at t.
    gate = flags(*inputs(panel,t))[2]
    i = (t-START)//STEP
    old = 0.
    rising = True
    for coin in ('BTC','ETH'):
        closes = panel[coin]
        old += float(closes[i-5])/float(closes[i-101])-1
        rising &= bool(closes[i-1]>closes[i-5])
    if gate != (old<0 and rising):
        raise ValueError('recovery disagreement')
    return gate


def raw_signals(root):
    guard(END)
    root = Path(root)
    panel = tables(root)
    raw, sources, digest = {}, {}, sha256()
    for coin in SYMBOLS:
        folder = root/('m193' if coin=='ETH' else 'm195transfer')
        bars,rates,indices = signals(folder,coin,digest)
        rows,cache = [],{}
        for i in indices:
            t = bars[i]['time']
            gate = recovery(panel,t)
            px,up = quotes(root/'m199transfer',coin,t,sources,cache)
            j = i + duration(bars,i,px,up,'Adaptive')
            end = bars[j]['time']
            guard(end)
            if not bars[j]['volume']>0 or not bars[i]['low']<=px<=bars[i]['high']:
                raise ValueError('unpriced trade')
            sell = bars[j]['open']
            carry = sum(x['open']*rates.get(x['time'],0.) for x in bars[i+1:j+1])
            returns = [(sell-px-carry-(px+sell)*bp/10000)/px for bp in (7,14)]
            rows.append((gate,(t+5*M,end,*returns)))
        raw[coin] = rows
    if digest.hexdigest()!=PANELS or sha256(json.dumps(sorted(sources.items())).encode()).hexdigest()!=AUX:
        raise ValueError('archive mismatch')
    return raw


def select(rows,start,stop,filtered):
    guard(stop)
    trades = []
    free = start
    eligible = 0
    for gate,trade in rows:
        t,end,r7,r14 = trade
        guard(end)
        if not (start <= t-5*M and end < stop) or (filtered and not gate):
            continue
        eligible += 1
        if t>=free:
            trades.append(trade)
            free = end
    return trades,eligible


def run(root=Path('/tmp')):
    raw = raw_signals(root)
    out = []
    for period,start,stop in PERIODS:
        chosen = {(coin,g):select(raw[coin],start,stop,g) for coin in PEERS for g in (False,True)}
        for bp in (7,14):
            for name in (*PEERS, 'Basket'):
                coins = PEERS if name=='Basket' else (name,)
                for gated in (False,True):
                    series = {c:chosen[c,gated][0] for c in coins}
                    trades,_ = simulate(series,bp,start)
                    if not gated:
                        excluded = top5(weekly(trades))
                        ref = summarize(trades,excluded)
                        original = {c:{v[0] for v in rows} for c,rows in series.items()}
                    stat = summarize(trades,excluded)
                    unlocked = sum(r[0] not in original[c] for c,rows in series.items() for r in rows)
                    out.append(dict(period=period,bp=bp,model=name,rule='M19.123' if gated else 'base',
                                    signals=sum(chosen[c,False][1] for c in coins),
                                    selected=sum(chosen[c,gated][1] for c in coins),
                                    unlocked=unlocked,trades=stat['n'],weeks=stat['weeks'],
                                    net=stat['total'],closed_dd_pct=stat['dd_pct'],
                                    own_ex5=stat['own'],base_ex5=stat['common'],
                                    passes=bool(gated and ref['own'] is not None and passed(stat,ref))))
    return out


if __name__=='__main__':
    write(run(Path(sys.argv[1]) if len(sys.argv)>1 else Path('/tmp')),'transfer130.csv')
