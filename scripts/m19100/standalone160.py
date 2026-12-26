"""M19 standalone profile rules. UTC hourly signals on closed OKX bars only."""
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

from history import guard, M
from portfolio120 import START, END, write
from switch130 import BEGIN, PERIODS
from weeks import summarize

COINS = ('ALGO','ETH','SOL','XRP','ADA','DOGE')
PIN = '645aef85b4b67f0adda1a8447fef9efb0f2370a91a67d2cef31630afa9d70a72'
Q = 15*M


def directions(prior,candle,profile):
    """Return signs of breakout, profile-aligned breakout, D sweep reversal."""
    if len(prior)!=16 or profile not in ('P','b','D','neutral'):
        raise ValueError('profile')
    upper = max(x['high'] for x in prior[-8:])
    lower = min(x['low'] for x in prior[-8:])
    close = candle['close']
    base = 1 if close>upper else -1 if close<lower else 0
    aligned = base if (profile,base) in (('P',1),('b',-1)) else 0
    sweep = 0
    if profile=='D' and lower<close<upper:
        down,up = candle['low']<lower,candle['high']>upper
        sweep = 1 if down and not up else -1 if up and not down else 0
    return dict(base=base,Pb=aligned,D=sweep)


def unit(bars,rates,i,sign):
    """Position opens at i and exits at i+16. Include funding at exit."""
    guard(bars[i+16]['time'])
    x,y = bars[i]['open'],bars[i+16]['open']
    if (sign not in (-1,1) or not 0<x<math.inf or not 0<y<math.inf
            or min(bars[i]['volume'],bars[i+16]['volume'])<=0):
        raise ValueError('unpriced trade')
    paid = math.fsum(b['open']*rates.get(b['time'],0.) for b in bars[i+1:i+17])
    return {bp:(sign*(y-x-paid)-(x+y)*bp/10000)/x for bp in (7,14)}


def events(bars,rates,shape):
    result = {k:[] for k in ('base','Pb','D')}
    for n in range(17,len(bars)-17):
        t = bars[n]['time']
        if t<BEGIN or t%(60*M):
            continue
        guard(t+255*M)
        prior = bars[n-17:n-1]
        decision = directions(prior,bars[n-1],shape(prior))
        for mode,sign in decision.items():
            if sign:
                result[mode].append((t+Q,t+17*Q,sign,unit(bars,rates,n+1,sign)))
    return result


def account(rows,start,stop,bp):
    guard(stop)
    if start>=stop or bp not in (7,14):
        raise ValueError('window')
    free = start
    cash = 1000.
    trades = []
    longs = 0
    for entry,end,sign,ret in rows:
        guard(end)
        if entry<free or end>=stop:
            continue
        if cash<=0:
            raise ValueError('insolvent')
        size = min(cash,1000.)/(1+bp/10000)
        pnl = size*ret[bp]
        cash += pnl
        free = end
        trades.append((end,pnl))
        longs += int(sign==1)
    summary = summarize(trades,set())
    return dict(n=len(trades),longs=longs,shorts=len(trades)-longs,
                weeks=summary['weeks'],net=summary['total'],
                dd_pct=summary['dd_pct'],ex5=summary['own'])


def run(root=Path('/tmp')):
    from profile160 import shape
    guard(END)
    digest = sha256()
    grid = list(range(START,END,Q))
    out = []
    for coin in COINS:
        folder = 'm193' if coin in ('ALGO','ETH') else 'm195transfer'
        raw = (Path(root)/folder/f'{coin}.json').read_bytes()
        digest.update(raw)
        panel = json.loads(raw)
        bars = panel['bars']
        rates = {int(k):v for k,v in panel['rates'].items()}
        if ([x['time'] for x in bars]!=grid or sorted(rates)!=grid[::32]
                or not all(math.isfinite(x) for x in rates.values())):
            raise ValueError('panel grid')
        series = events(bars,rates,shape)
        for period,start,stop in PERIODS:
            for bp in (7,14):
                for rule,rows in series.items():
                    out.append(dict(period=period,bp=bp,coin=coin,rule=rule,
                                    **account(rows,start,stop,bp)))
    if digest.hexdigest()!=PIN:
        raise ValueError('archive drift')
    guard(END)
    write('standalone160.csv',out)
    return out


if __name__=='__main__':
    run(Path(sys.argv[1]) if len(sys.argv)>1 else Path('/tmp'))
