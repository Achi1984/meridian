"""RE02–05. Standalone long-only daily channels; no leverage or pyramiding.

Run python channel190.py /tmp with the original M19.185 and OKX archives.
Each account starts with 1000 USDT and resets per market, period, channel and fee.
"""
from pathlib import Path
import math
import json
from hashlib import sha256
import sys

from history import guard
import historical185 as earlier
from short125 import NAMES, STEP, DAY, START, END, DIGEST
from portfolio120 import write
from weeks import summarize

STOP=1796083200000  # 2026-12-01 00:00 UTC, exclusive
CHANNELS=((20,10),(55,20))


def events(high,low,close,n,m):
    guard()
    if (type(n) is not int or type(m) is not int or (n,m) not in CHANNELS
            or not len(high)==len(low)==len(close)):
        raise ValueError('channel or shape')
    if any(isinstance(v,bool) or not math.isfinite(v) for series in (high,low,close) for v in series):
        raise ValueError('invalid price')
    active=False
    out=[]
    for i in range(n,len(close)):
        if not active and close[i]>max(high[i-n:i]):
            active=True
            out.append((i,1))
        elif active and close[i]<min(low[i-m:i]):
            active=False
            out.append((i,-1))
    return out


def _early(root,s):
    files=[earlier.source(root,s,month,False)[0] for month in earlier.MONTHS]
    files.extend(p for p,_ in earlier.supplements(root,s))
    bars={}
    for path in files:
        for r in earlier.rows(path):
            t=int(r[0])
            guard(t+STEP)
            if int(r[6])!=t+STEP-1 or t in bars:
                raise ValueError('duplicate or malformed bar')
            bars[t]=tuple(map(float,r[1:6]))
    rates=earlier.settlements(((int(r[0]),int(r[1]),float(r[2])) for month in earlier.MONTHS
                               for r in earlier.rows(earlier.source(root,s,month,True)[0])),s=s)
    return bars,rates


def _okx(root,s,digest):
    raw=(root/('m193' if s=='ETH' else 'm195transfer')/f'{s}.json').read_bytes()
    digest.update(raw)
    panel=json.loads(raw)
    if [r['time'] for r in panel['bars']]!=list(range(START,END,STEP)):
        raise ValueError('OKX time grid')
    bars={r['time']:tuple(r[k] for k in ('open','high','low','close','volume'))
          for r in panel['bars'] if r['time']<STOP}
    rates={int(t):r for t,r in panel['rates'].items() if int(t)<STOP}
    if sorted(rates)!=list(range(START,STOP,32*STEP)):
        raise ValueError('OKX settlements')
    return bars,rates


def prepare(bars,rates,start,stop):
    guard(stop)
    if sorted(bars)!=list(range(start,stop,STEP)):
        raise ValueError('bar gap')
    prices={}
    for t,(o,h,l,c,v) in bars.items():
        if (not 0<l<=min(o,c)<=max(o,c)<=h<math.inf or not 0<=v<math.inf
                or (v==0 and t%DAY in (STEP,DAY-STEP))):
            raise ValueError('invalid OHLCV')
        prices[t]=o
    if any(t not in prices or not math.isfinite(r) for t,r in rates.items()):
        raise ValueError('funding event')
    high,low,close=[],[],[]
    for d in range(start,stop,DAY):
        high.append(max(bars[t][1] for t in range(d,d+DAY,STEP)))
        low.append(min(bars[t][2] for t in range(d,d+DAY,STEP)))
        close.append(bars[d+DAY-STEP][3])
    return high,low,close,prices


def simulate(signals,prices,rates,start,stop,bp):
    guard(stop)
    if start%DAY or stop%DAY or stop<=start or bp not in (7,14):
        raise ValueError('run bounds')
    terminal=stop-DAY+STEP
    # At the final executable open, allow normal exits but no new entries.
    instructions=[]
    for i,side in signals:
        t=start+(i+1)*DAY+STEP
        if t<terminal or (t==terminal and side==-1):
            instructions.append((t,side))
    forced=bool(instructions and instructions[-1][1]==1)
    if forced:
        instructions.append((terminal,-1))
    cash=1000.
    trades=[]
    fee=bp/10000
    total_fees=total_funding=0.
    if len(instructions)%2:
        raise ValueError('unpaired event')
    for j in range(0,len(instructions),2):
        entry,a=instructions[j]
        exit_at,b=instructions[j+1]
        if (a,b)!=(1,-1) or not start<entry<exit_at<stop:
            raise ValueError('trade sequence')
        x,y=prices[entry],prices[exit_at]
        if cash<=0:
            raise ValueError('capital exhausted')
        q=min(cash,1000.)/((1+fee)*x)
        fees=q*(x+y)*fee
        funding=-q*math.fsum(prices[t]*r for t,r in rates.items() if entry<t<=exit_at)
        net=q*(y-x)-fees+funding
        total_fees+=fees
        total_funding+=funding
        cash+=net
        trades.append((exit_at,net))
    z=summarize(trades,set())
    return dict(trades=len(trades),forced=forced,forced_net=trades[-1][1] if forced else None,
                weeks=z['weeks'],net=z['total'],ex5=z['own'],closed_dd_pct=z['dd_pct'],
                fees=total_fees,funding=total_funding)


def run(root=Path('/tmp')):
    guard(END)
    root=Path(root)
    digest=sha256()
    out=[]
    for venue,start,stop in [('Binance',earlier.START,earlier.END),('OKX',START,STOP)]:
        for s in NAMES:
            bars,rates=_early(root,s) if venue=='Binance' else _okx(root,s,digest)
            high,low,close,prices=prepare(bars,rates,start,stop)
            for n,m in CHANNELS:
                signals=events(high,low,close,n,m)
                for bp in (7,14):
                    out.append(dict(venue=venue,symbol=s,start_ms=start,stop_exclusive_ms=stop,
                                    channel=f'{n}/{m}',bp=bp,
                                    **simulate(signals,prices,rates,start,stop,bp)))
    if digest.hexdigest()!=DIGEST:
        raise ValueError('OKX archive drift')
    return out


if __name__=='__main__':
    write('channel190.csv',run(Path(sys.argv[1]) if len(sys.argv)>1 else Path('/tmp')))
