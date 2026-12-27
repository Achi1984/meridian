"""M23.11–20. Separate the execution venue from exchange-dependent selection."""
from hashlib import sha256
from pathlib import Path
import math
import sys
import pandas as pd
import numpy as np
import engine,bridge190,channel190,phases185,study185
from short125 import NAMES,DAY,STEP,DIGEST


def validate(rows):
    if len({x[0] for x in rows})!=len(rows):
        raise ValueError('duplicate timestamp')
    for t,end,r7,r14,s in rows:
        if not (bridge190.START+28*DAY<=t<end<bridge190.END and t%DAY==STEP and
                end==t+DAY and s in NAMES and math.isfinite(r7) and math.isfinite(r14)):
            raise ValueError('invalid contract')


def trade(p,rates,t,end,bp):
    x,y=p[t],p[end]
    if min(x,y)<=0 or bp not in (7,14) or end-t!=DAY or t%DAY!=STEP:
        raise ValueError('bad price or contract')
    q=100/x
    gross=q*(y-x)
    fee=q*(x+y)*bp/10000
    credit=-q*math.fsum(rates[u]*p[u] for u in range(t-STEP+32*STEP,end+1,32*STEP))
    return np.array([gross,credit,fee,gross+credit-fee])


def compare(a,b,orig,other,bp,period):
    def index(rows):
        validate(rows)
        return {(t,end,s):100*(r7 if bp==7 else r14) for t,end,r7,r14,s in rows}
    left,right=index(a),index(b)
    def account(book,keys,check=True):
        total=np.zeros(4)
        for t,end,s in sorted(keys):
            values=trade(*book[s],t,end,bp)
            if check and not math.isclose(values[-1],keys[t,end,s],rel_tol=0,abs_tol=1e-6):
                raise ValueError('ledger discrepancy')
            total+=values
        return total
    common=sorted(left.keys()&right.keys())
    orig_net=account(orig,left)
    replayed=account(other,left,False)
    native=account(other,right)
    common_a=account(orig,{k:left[k] for k in common})
    common_b=account(other,{k:right[k] for k in common})
    clocks={k[0] for k in left}&{k[0] for k in right}
    row=dict(period=period,bp=bp,okx=len(a),binance=len(b),same=len(common),
             different_symbol=len(clocks)-len(common),only_okx=len(a)-len(clocks),
             only_binance=len(b)-len(clocks))
    for label,v in [('okx',orig_net),('binance_fixed',replayed),('binance_native',native),
                    ('venue',replayed-orig_net),('selection',native-replayed),
                    ('matched',common_b-common_a)]:
        if not math.isclose(v[0]+v[1]-v[2],v[3],abs_tol=1e-8):
            raise ValueError('component discrepancy')
        row.update({label+'_'+k:x for k,x in zip(['gross','funding','fee','net'],v)})
    row.update(matched_okx=common_a[3],matched_binance=common_b[3],total_delta=native[3]-orig_net[3])
    return row


def run(root,source,out):
    inputs=[g[3] for g in engine.inputs(source) if g[0]=='OKX']
    if len(inputs)!=2 or inputs[0]!=inputs[1] or len(inputs[0])!=175:
        raise ValueError('OKX signal drift')
    a=inputs[0]
    slow,fast=phases185.build(root)
    long,side=bridge190.signals(root,slow)
    b=study185.route(dict(long=long,sideways=side),slow,fast,183)
    validate(b)
    if len(b)!=174:
        raise ValueError('Binance signal drift')
    pd.DataFrame(b,columns=['entry','exit','r7','r14','symbol'])[
        ['entry','exit','symbol','r7','r14']].to_csv(out/'native.csv',index=False)
    orig,other={},{}
    digest=sha256()
    for s in NAMES:
        bars,rates=channel190._okx(root,s,digest)
        orig[s]=({t:v[0] for t,v in bars.items() if v[4]>0},rates)
        other[s]=bridge190.market(root,s)[1:]
    if digest.hexdigest()!=DIGEST:
        raise ValueError('OKX archive drift')
    records=[]
    for bp in (7,14):
        for period in ('2024','2025','2026','all'):
            def subset(rows):
                return [r for r in rows if period=='all' or str(engine.day(r[0]).year)==period]
            records.append(compare(subset(a),subset(b),orig,other,bp,period))
        r=records[-1]
        if (r['same'],r['different_symbol'],r['only_okx'],r['only_binance'])!=(173,1,1,0):
            raise ValueError('overlap drift')
        for k in r.keys()-{'period','bp'}:
            if not math.isclose(r[k],math.fsum(x[k] for x in records[-4:-1]),abs_tol=1e-8):
                raise ValueError(('annual discrepancy',k))
    pd.DataFrame(records).to_csv(out/'venues.csv',index=False,float_format='%.9f')


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
