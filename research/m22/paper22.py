"""Private offline check of ALGO 240. Only summary metrics go to stdout."""
from hashlib import sha256
from pathlib import Path
from statistics import median
import json
import math
import sys
import zipfile

BAR = 900000
START = 1797845400000
END = 1796083200000  # Dec 1 UTC. December is operational evidence only.
LOCK = 1798758000000
DIGEST = '5dba9b5517ea388bb595a3708ed431cf150dafe72906ee36badc9065f68dcebe'


def close(a, b):
    if not math.isfinite(a) or not math.isfinite(b) or abs(a-b)>1e-8:
        raise ValueError('account mismatch')


def history(path):
    if sha256(path.read_bytes()).hexdigest()!=DIGEST:
        raise ValueError('archive')
    with zipfile.ZipFile(path) as source:
        data=json.loads(source.read('alt-results/ALGO.json'))
    bars=[b for b in data['bars'] if b['time']<END]
    rates={int(t):r for t,r in data['rates'].items() if int(t)<END}
    if ([b['time'] for b in bars]!=list(range(1792627200000,END,BAR))
            or set(rates)!=set(range(1792627200000,END,32*BAR))):
        raise ValueError('coverage')
    trades=[]
    available=100
    for i in range(100,len(bars)):
        if i<available:
            continue
        prev=bars[i-1]
        if (prev['high']>=bars[i-4]['open']*1.02 and prev['close']<prev['open']
                and prev['close']<=.995*prev['high']
                and prev['volume']>=1.5*median(b['volume'] for b in bars[i-97:i-1])):
            if i+16>=len(bars):
                return trades,1
            available=i+16
            paid=sum(b['open']*rates.get(b['time'],0) for b in bars[i+1:available+1])
            trades.append((bars[i]['open'],bars[available]['open'],paid))
    return trades,0


def reconcile(state, events):
    if (state['market']!='ALGO-USDT-SWAP' or state['version']!='V12.67'
            or state['minutes']!=240 or state['initial']!=1000 or state['live'] is not False
            or state['mode']!='paper' or state['position'] is not None
            or state['start']!=START or not START<state['observed_until']<LOCK
            or state['next']!=state['observed_until']):
        raise ValueError('state')
    pairs={}
    for e in events:
        t=e['at']
        if type(t)!=int or not START<=t<state['next'] or t%BAR:
            raise ValueError('timestamp')
        slot=pairs.setdefault(t,{})
        if e['action'] not in ('entry','exit') or e['action'] in slot:
            raise ValueError('duplicate or invalid action')
        slot[e['action']]=e
    cash=1000.
    trades=[]
    available=START
    for t,pair in sorted(pairs.items()):
        if len(pair)!=2 or t<available:
            raise ValueError('unpaired or overlap')
        buy,sell=pair['entry'],pair['exit']
        available=t+16*BAR
        if sell['exit_time']!=available or available>=state['next']:
            raise ValueError('exit')
        x,y=buy['entry'],sell['price']
        if not (x>0 and y>0 and cash>0):
            raise ValueError('price or budget')
        q=min(cash,1000.)/x
        close(buy['funding'],0)
        for e in (buy,sell):
            close(e['entry'],x)
            close(e['qty'],q)
            close(e['entry_fee'],q*x*.0007)
        paid=sell['funding']
        gross=q*(y-x)
        fee=q*(x+y)*.0007
        net=gross-fee-paid
        close(sell['exit_fee'],q*y*.0007)
        close(sell['gross'],gross)
        close(sell['net'],net)
        shadow=sell['alternatives']['fixed']
        for field,value in dict(exit_time=available,price=y,cost=fee,funding=paid,
                                net=net,stress=net-fee).items():
            close(shadow[field],value)
        cash+=net
        trades.append((x,y,paid/q))
    if len(trades)!=state['closed']:
        raise ValueError('missing trade')
    for amount in (state['cash'],state['equity'],state['net']+1000):
        close(amount,cash)
    return trades


def metrics(trades,mult):
    cash=1000.
    pnl=[]
    for x,y,paid in trades:
        if cash<=0:
            raise ValueError('insolvent')
        q=min(cash,1000.)/x
        net=q*((y-x)-mult*.0007*(x+y)-paid)
        cash+=net
        pnl.append(net)
    return dict(n=len(pnl),net=sum(pnl),ex3=sum(pnl)-sum(sorted(
        (v for v in pnl if v>0),reverse=True)[:3]))


def main(snapshot,archive):
    state=json.loads((snapshot/'state.json').read_text())
    tape=[e for file in (snapshot/'events').glob('*.json') for e in json.loads(file.read_text())]
    paper=reconcile(state,tape)
    baseline,pending=history(archive)
    print(json.dumps(dict(historical=[metrics(baseline,m) for m in (1,2)],pending=pending,
                          paper=[metrics(paper,m) for m in (1,2)]),indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
