"""One-bar passive proxy. Keep unfilled orders on the shared opportunity calendar."""
import sys
from pathlib import Path
from decimal import Decimal as D, ROUND_FLOOR,ROUND_CEILING
import pandas as pd
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/d) for d in ('btc141-150','qt261-280')]
from horizon150 import H,net
from wallet import weight


def fill(side,opening,low,high):
    o,l,h=map(lambda x:D(str(x)),(opening,low,high))
    if side not in (-1,1) or not 0<l<=o<=h:
        raise ValueError('bad candle')
    limit=(o*(1-D(side)*D('.0002'))).quantize(D('.1'),rounding=ROUND_FLOOR if side==1 else ROUND_CEILING)
    if (side==1 and l<limit) or (side==-1 and h>limit):
        return float(limit)
    return None


def account(events,h,mode,bp):
    nav=fixed=high=best=1000.
    dd=kdd=0.
    hist=[]
    tape=[]
    fee=bp if mode=='taker' else 2*(bp//11)
    for x in events:
        year=x['time'].year
        if year<2025:
            continue
        w=weight(hist)
        px=x['opening'] if mode=='taker' else x['limit']
        r=net(x,px,fee,bp) if px is not None else 0.
        base=x['r'+str(bp)]
        if mode=='taker' and abs(r-base)>1e-10:
            raise ValueError('taker reconciliation')
        if year==2026:
            nav*=1+w*r
            fixed*=1+.01*r
            best=max(best,nav)
            high=max(high,fixed)
            kdd=max(kdd,1-nav/best)
            dd=max(dd,1-fixed/high)
            tape.append(dict(time=x['time'],h=h,mode=mode,bp=bp,filled=int(px is not None),
                             price=px,prior=len(hist),w=w,ret=r,taker=base,fixed=fixed,kelly=nav))
        if px is not None:
            hist.append(r)
    missed=[r['taker'] for r in tape if not r['filled']]
    return dict(h=h,mode=mode,bp=bp,n=len(tape),filled=len(tape)-len(missed),
                missed_wins=sum(x>0 for x in missed),avoided_losses=sum(x<0 for x in missed),
                missed_usdt=10*sum(max(0,x) for x in missed),avoided_usdt=-10*sum(min(0,x) for x in missed),
                fixed=fixed,dd_pct=100*dd,used=sum(r['filled'] and r['w']>0 for r in tape),
                kelly=nav,kdd_pct=100*kdd),tape


def run(ref=None):
    out=[]
    for h in H:
        a=pd.read_csv(ROOT/f'btc141-150/h{h}.csv',parse_dates=['time'])
        if (a.time.diff().dropna()<=pd.Timedelta(minutes=h)).any() or not (a.h==h).all():
            raise ValueError('overlap')
        events=a.to_dict('records')
        for x in events:
            args=[x[k] for k in ('side','opening','low','high')]
            x['limit']=fill(*args)
            if ref and ref(*args)!=x['limit']:
                raise ValueError('different fill')
        tape=[]
        for bp in (11,22):
            for mode in ('taker','maker'):
                stats,rows=account(events,h,mode,bp)
                out.append(stats)
                tape.extend(rows)
        if not ref:
            pd.DataFrame(tape).to_csv(f'tape{h}.csv',index=False,float_format='%.12g')
    if not ref:
        pd.DataFrame(out).to_csv('accounts.csv',index=False,float_format='%.12g')

if __name__=='__main__':
    run()
