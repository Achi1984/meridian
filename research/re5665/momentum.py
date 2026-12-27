"""RE60. Month-start reconstitution using prior-day constituents only."""
from indices import ERAS,stats,COLS
from fetch import universe
import pandas as pd
import numpy as np


# Last adjusted close equals unadjusted close in the archive for these four names.
# Cash-in-lieu for APC for a fractional OXY allocation. ANDV aggregate election
# mix at MPC opening price, held as receivable until after that rebalance.
def redemption(stock,t):
    return {('GMCR-201603','2016-03-03'):92.,('ARG-201605','2016-05-23'):143.,
            ('APC-201908','2019-08-09'):59+.2934*46.31,
            ('ANDV-201809','2018-10-01'):(22.9*152.27+128.2*1.87*81.610001)/151.1}.get((stock,str(t.date())))

def run(c,o,m,settle=True):
    ranks=(c/c.shift(126)-1).where(m)
    out=[];ledger=[];flags=[]
    for era,(start,end) in ERAS.items():
        days=c.loc[start:end].index
        for label,bp,fix in [('base',5,.35),('stress',10,.70)]:
            cash=1000.;book={};eq=[];trades=[]
            for t in days:
                k=c.index.get_loc(t)
                prev=c.index[k-1]
                rebal=prev.month!=t.month
                reserve=0.
                for stock in list(book):
                    if rebal or not m.at[prev,stock]:
                        basis,q,entry=book.pop(stock)
                        x=o.at[t,stock]
                        if not np.isfinite(x) or x<=0:
                            paid=redemption(stock,t) if settle else None
                            value=max(0.,q*paid*(1-bp/10000)-fix) if paid else 0.
                            reserve+=value
                            flags.append((era,label,t,stock,'conversion_proxy' if paid else 'unpriced_exit_full_loss'))
                        else:
                            value=max(0,q*x*(1-bp/10000)-fix)
                        cash+=value
                        trades.append((t,value-basis))
                        ledger.append((era,label,stock,entry,t,basis,value-basis))
                if rebal and t!=days[-1]:
                    assert not book
                    rank=ranks.loc[prev]
                    top=rank[(rank>0)&np.isfinite(rank)].sort_values(ascending=False,kind='stable').index[:5]
                    size=(cash-reserve)/5
                    for stock in top:
                        x=o.at[t,stock]
                        if not np.isfinite(x) or x<=0 or size<=2*fix:
                            flags.append((era,label,t,stock,'skip_buy'))
                            continue
                        book[stock]=(size,(size-fix)/(x*(1+bp/10000)),t)
                        cash-=size
                equity=cash
                for stock in list(book):
                    basis,q,entry=book[stock]
                    x=c.at[t,stock]
                    if not np.isfinite(x) or x<=0:
                        paid=redemption(stock,t) if settle else None
                        value=q*paid if paid else 0.
                        cash+=value
                        equity+=value
                        flags.append((era,label,t,stock,'cash_or_fraction' if paid else 'unpriced_close_full_loss'))
                        del book[stock]
                        trades.append((t,value-basis))
                        ledger.append((era,label,stock,entry,t,basis,value-basis))
                    elif t==days[-1]:
                        value=max(0,q*x*(1-bp/10000)-fix)
                        trades.append((t,value-basis))
                        ledger.append((era,label,stock,entry,t,basis,value-basis))
                        equity+=value
                    else: equity+=q*x
                eq.append(equity)
            out.append((era,'stocks_top5',label,*stats(eq,trades)))
    pd.DataFrame(ledger,columns='era cost stock entry exit basis pnl'.split()).to_csv('stock_trades.csv',index=False,float_format='%.5f')
    pd.DataFrame(flags,columns='era cost date stock flag'.split()).to_csv('stock_flags.csv',index=False)
    return pd.DataFrame(out,columns=COLS)

if __name__=='__main__':
    panel=universe()
    run(*panel,settle=False).to_csv("stock_missing_stress.csv",index=False,float_format="%.6f")
    run(*panel).to_csv('stocks.csv',index=False,float_format='%.6f')
