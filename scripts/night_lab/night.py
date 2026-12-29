"""Read-only BTC-led signal research. One control and one cost stress per idea."""
from datetime import datetime, timezone
from pathlib import Path
import json
import math
from statistics import median
import time

BAR = 900000
DAY = BAR*96
IDEAS = ('lag','runner','short')


def check(bars, start):
    if len(bars)!=5760 or start%DAY:
        raise ValueError('history')
    for i,b in enumerate(bars):
        if b['time']!=start+i*BAR:
            raise ValueError('time')
        if not all(math.isfinite(b[k]) and b[k]>0 for k in ('open','close','high','low','volume')):
            raise ValueError('bad bar')
        if not b['low']<=min(b['open'],b['close'])<=max(b['open'],b['close'])<=b['high']:
            raise ValueError('range')


def factory(btc, bars, i):
    b = bars[i-1]
    vol = b['volume']/median(k['volume'] for k in bars[i-97:i-1])
    move = btc[i-1]['close']/btc[i-4]['open']-1
    alt = b['close']/bars[i-4]['open']-1
    side = 1 if move>0 else -1
    if abs(move)>=.006 and 0<=side*alt<abs(move)/2 and vol>=.5:
        yield 'lag',side
    if vol>=2 and b['close']>max(k['high'] for k in bars[i-21:i-1]):
        yield 'runner',1
    if (vol>=1.5 and b['high']>=1.02*bars[i-4]['open'] and
            b['close']<b['open'] and b['close']<=.995*b['high']):
        yield 'short',-1


def replay(btc,bars,rates,hours):
    start=btc[0]['time']
    check(btc,start)
    check(bars,start)
    if hours not in (1,2,4,8) or set(rates)!=set(range(start,start+60*DAY,hours*4*BAR)):
        raise ValueError('funding gap')
    if any(not math.isfinite(x) or abs(x)>=1 for x in rates.values()):
        raise ValueError('funding value')
    free = dict.fromkeys(IDEAS,0)
    trades=[]
    for i in range(100,len(bars)-4):
        if i<4032<=i+4:
            continue
        for idea,side in factory(btc,bars,i):
            if i<free[idea]:
                continue
            free[idea]=i+4
            entry,exit_price=bars[i]['open'],bars[i+4]['open']
            qty=1000/entry
            gross=side*qty*(exit_price-entry)
            funding=side*qty*sum(b['open']*rates.get(b['time'],0) for b in bars[i+1:i+5])
            cost=qty*(entry+exit_price)*.0007
            net=gross-cost-funding
            trades.append(dict(strategy=idea,i=i,time=bars[i]['time'],side=side,
                               window='early' if i<4032 else 'late',gross=gross,
                               funding=funding,cost=cost,net=net,stress=net-cost))
    return trades


def report(trades):
    for idea in IDEAS:
        for period in ('early','late'):
            seq=[t for t in trades if t['strategy']==idea and t['window']==period]
            net=math.fsum(t['net'] for t in seq)
            stress=math.fsum(t['stress'] for t in seq)
            peak=balance=dd=0
            for t in seq:
                balance+=t['net']
                peak=max(peak,balance)
                dd=max(dd,peak-balance)
            yield dict(idea=idea,window=period,n=len(seq),days=len({t['time']//DAY for t in seq}),
                       net=round(net,2),stress=round(stress,2),dd=round(dd,2),
                       ex_best=round(stress-max((t['stress'] for t in seq),default=0),2))


# This unregistered legacy process cannot evaluate the rolling holdout.
# Leave more than the entire eight-minute job timeout before the boundary.
CUTOFF_MS = 1798761600000
BUFFER_MS = 600000


def legacy_window(now_ms):
    if type(now_ms) is not int or not 1577836800000 <= now_ms < CUTOFF_MS - BUFFER_MS:
        raise ValueError("legacy research closed or invalid clock")
    end = now_ms // DAY * DAY
    return end - 60 * DAY, end


def main():
    start, end = legacy_window(time.time_ns() // 1000000)
    from transfer import _load
    from verify import verify
    archive=json.loads(Path('archive/output/history.json').read_text())
    btc=archive['bars']
    check(btc,start)
    print('BTC archive end',datetime.fromtimestamp(end/1000,timezone.utc).isoformat())
    print('|Asset|Idee|Fenster|n|Tage|Netto|Stress|Stress ohne besten|DD|')
    print('|---|---|---|---:|---:|---:|---:|---:|---:|')
    for symbol in ('ETH','SOL'):
        bars,rates,_,hours=_load(symbol+'-USDT-SWAP',start,end)
        trades=replay(btc,bars,rates,hours)
        verify(btc,bars,rates,trades)
        rows=list(report(trades))
        Path(symbol+'.json').write_text(json.dumps(dict(bars=bars,rates=rates,rows=rows,
            trades=trades,hours=hours),allow_nan=False))
        for r in rows:
            print('|'+symbol+'|{idea}|{window}|{n}|{days}|{net}|{stress}|{ex_best}|{dd}|'.format(**r))


if __name__=='__main__':
    main()
