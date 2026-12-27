"""Secondary diagnostic. Liquidation-value paths, no selection on drawdown."""
import numpy as np
import pandas as pd
import risk51,external210,panel205


def carry_path(rows,market,grid,bp):
    spot,perp,rates=market
    path=np.zeros(len(grid))
    total=0.
    cursor=0
    for r in rows.itertuples():
        i,j=grid.searchsorted([r.entry_ms,r.exit_ms])
        if i<cursor or grid[i]!=r.entry_ms or grid[j]!=r.exit_ms:
            raise ValueError('carry calendar')
        path[cursor:i]=total
        funding=0.
        qs,qp=r.leg/r.spot_in,r.leg/r.perp_in
        for k in range(i,j+1):
            t=grid[k]
            if isinstance(spot,dict) and t not in spot and i<k<j:
                funding+=qp*perp[t]*rates.get(t,0.)
                path[k]=np.nan
                continue
            x,y=spot[t],perp[t]
            if k>i:
                funding+=qp*y*rates.get(t,0.)
            pnl=qs*(x-r.spot_in)+qp*(r.perp_in-y)+funding
            path[k]=total+pnl-(2*r.leg+qs*x+qp*y)*bp/10000
        total+=r.net
        if abs(path[j]-total)>1e-6:
            raise ValueError('carry exit')
        cursor=j
    path[cursor:]=total
    return path


def history(book,grid):
    stamps=sorted(book.delta)
    pnl=np.r_[0.,np.cumsum([book.delta[t] for t in stamps])]
    return pnl[np.searchsorted(stamps,grid,side='right')]


def sources(root):
    for symbol in ('BTC','ETH'):
        _,spot=panel205.build(root,symbol)
        _,futures,rates=external210.perp(root,symbol)
        yield symbol,(spot,futures,rates)


def measure(era,bp,core,hedge,trades,markets):
    start,end=risk51.WINDOWS[era]
    grid=np.arange(start,end,risk51.Q)
    ok=~np.isin(grid,list(core.missing|hedge.missing))
    c=history(core,grid)
    h=history(hedge,grid)
    period={'early':'2022-23','OKX':'2024-26'}[era]
    d=trades[(trades.era==period)&(trades.bp==bp)&(trades.rule=='positive')]
    carry=.1*sum(carry_path(d[d.symbol==s],m,grid,bp) for s,m in markets.items())
    ok&=~np.isnan(carry)
    paths=dict(defensive=c,cash=.8*c,short=.8*c+h,carry=.8*c+carry,split=.8*c+.5*(h+carry))
    for name,p in paths.items():
        nav=np.r_[1000.,1000+p[ok]]
        if not np.isfinite(nav).all() or min(nav)<=0:
            raise ValueError('invalid path')
        dd=1-nav/np.maximum.accumulate(nav)
        yield dict(era=era,bp=bp,model=name,n=ok.sum(),missing=(~ok).sum(),
            net=nav[-1]-1000,dd_pct=100*max(dd),trough=pd.Timestamp(grid[ok][dd.argmax()-1],unit='ms'))
