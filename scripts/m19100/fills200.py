"""Independent implementation from the published BTC specification; no imported strategy code."""
import csv,sys,math
from pathlib import Path
from datetime import datetime,timezone,timedelta
from hashlib import sha256
from history import guard
from portfolio120 import write

BASE='https://raw.githubusercontent.com/Ousnik-Pradhan/btc-donchian-breakout-strategy/6daa0b7f848c73835ec89ae7c3e06d977620f8b4/'
BARS='btc_4h_data_2018_to_2025.csv'
TRADES='results_2020_to_2026_available/trades.csv'
STEP=timedelta(hours=4)

def rows(path,digest):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=digest:
        raise ValueError('input drift')
    return list(csv.DictReader(raw.decode().splitlines()))

def load(root):
    guard()
    raw=rows(root/BARS,'f133d6fec320911b919ef0d7064cced9e2579a641ac98dcf5b9eb4af4b3fcbe8')
    log=rows(root/Path(TRADES).name,'e9739a49d7940800320309e491603b8114e0f358207cee8191ef80226ec60a3b')
    if raw[-1]['Open time'].strip():
        raise ValueError('expected undated final row')
    bars={}
    for r in raw[:-1]:
        t=datetime.fromisoformat(r['Open time'].strip()).replace(tzinfo=timezone.utc)
        guard(int((t+STEP).timestamp()*1000))
        if t.year<2019:
            continue
        if t in bars:
            raise ValueError('duplicate')
        bars[t]=tuple(float(r[k]) for k in ('Open','High','Low','Close'))
    return bars,log

def replay(bars):
    cash=peak=10000.
    qty=0.
    paused=below=False
    history=[]
    closed=[]
    for t,(o,h,l,c) in sorted(bars.items()):
        prev=history[-1] if history else c
        tr=max(h,prev)-min(l,prev)
        atr=(13*atr+tr)/14 if history else tr
        ema=ema+(c-ema)*2/201 if history else c
        history.append(c)
        stamp=t+STEP
        if stamp.year<2020:
            continue
        if paused:
            below=below or c<ema
            # Published breaker log permits a new qualifying signal at re-arm.
            if below and c>ema:
                peak=cash
                paused=below=False
            else:
                continue
        equity=cash+qty*c
        peak=max(peak,equity)
        if qty:
            high=max(high,c)
            breaker=equity<=.85*peak
            reason=('channel' if c<=min(history[-10:]) else 'trail' if c<=.92*high else 'breaker' if breaker else '')
            if reason:
                closed.append((entry,stamp,reason,qty))
                cash+=qty*c*.999
                qty=0.
                paused=breaker
        elif c>ema and c>max(history[-21:-1]) and atr>0:
            qty=min(cash/1.001,cash*.01*c/atr)/c
            cash-=qty*c*1.001
            high=c
            entry=stamp
    return closed

def run(root):
    bars,log=load(root)
    trades=replay(bars)
    model={(a,b):(why,q) for a,b,why,q in trades}
    out=[]
    for r in log:
        a,b=[datetime.fromisoformat(r[k+'_time']) for k in ('entry','exit')]
        x,y,q=[float(r[k]) for k in ('entry_price','exit_price','qty_btc')]
        if bars[a-STEP][3]!=x or bars[b-STEP][3]!=y:
            raise ValueError('published close')
        u,v=bars[a][0],bars[b][0]
        why,size=model.get((a,b),('',0))
        net=lambda i,j,bp:q*(j-i-(i+j)*bp/10000)
        if abs(net(x,y,10)-float(r['net_pnl_usdt']))>1e-6:
            raise ValueError('fee')
        out.append(dict(entry=a.isoformat(),exit=b.isoformat(),timing=bool(why),
             model_reason=why,log_reason=r['exit_reason'],reason=why==r['exit_reason'],size_match=abs(q-size)<1e-7,
             published=net(x,y,10),next_open=net(u,v,10),next_double=net(u,v,20)))
    write('fills200.csv',out)
    print(len(bars),len(trades),len(out),{k:math.fsum(r[k] for r in out) for k in ('timing','reason','size_match','published','next_open','next_double')})

if __name__=='__main__':
    run(Path(sys.argv[1]))
