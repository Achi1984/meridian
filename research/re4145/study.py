from collections import defaultdict
import numpy as np
import pandas as pd
from data import COINS, PERIODS, data

MODELS=['ordered','range','return']
CAP=1000/6


def detect(close):
    # Integer ticks avoid floating point errors at exactly 3 percent.
    ticks=np.rint(np.asarray(close)*1e8)
    if np.nanmax(ticks)>9e16:
        raise ValueError('overflow')
    w=np.lib.stride_tricks.sliding_window_view(ticks,5)
    valid=np.isfinite(w).all(axis=1)
    a=np.nan_to_num(w).astype(np.int64)
    span=valid & (100*a.max(axis=1)>103*a.min(axis=1))
    return np.column_stack((span & (a.argmin(axis=1)<a.argmax(axis=1)),span,
                            valid & (100*a[:,4]>103*a[:,0])))


def replay(df,mask,bp,delay):
    # Index i denotes open time. Window k:k+5 becomes known at k+5.
    fee=bp/10000
    opening,closing=df.open.to_numpy(),df.close.to_numpy()
    equity=np.zeros(len(df))
    cash=CAP
    free=0
    trades=[]
    missed=0
    for k in np.flatnonzero(mask):
        signal=k+5
        buy=signal+delay//15
        sell=buy+4
        if signal<free:
            continue
        if sell>=len(df) or not np.isfinite(opening[k:sell+1]).all():
            missed+=1
            continue
        units=cash/(opening[buy]*(1+fee))
        proceeds=units*opening[sell]*(1-fee)
        equity[free:buy]=cash
        equity[buy:sell]=units*closing[buy:sell]
        trades.append((df.index[signal],df.index[buy],df.index[sell],proceeds-cash))
        cash=proceeds
        free=sell
    equity[free:]=cash
    return equity,trades,missed


def metrics(eq,trades,initial,missed):
    weeks=defaultdict(float)
    pnl=[]
    for _,_,exit_time,p in trades:
        pnl.append(p)
        weeks[exit_time.strftime('%G-%V')]+=p
    def top5(xs):
        return sum(sorted((x for x in xs if x>0),reverse=True)[:5])
    net=eq[-1]-initial
    assert abs(sum(pnl)-net)<1e-6
    dd=100*max(1-eq/np.maximum.accumulate(np.maximum(initial,eq)))
    return len(pnl),net,dd,net-top5(pnl),net-top5(weeks.values()),missed


def orders(weight,skew):
    mult=np.clip(1+(.5-weight)/.2,0,2) if skew else 1
    return round(100*mult,8),round(100*(2-mult),8)


def compare_books():
    b=pd.read_csv('books230.csv')
    if not (len(b)==24 and b.ts.is_unique and b.ts.between(1798305800000,1798306200000).all()
            and (b.bid<b.ask).all() and (b[['bid1_usdt','ask1_usdt']]>0).all().all()):
        raise ValueError('book coverage')
    rows=[]
    for w in [.3,.5,.7]:
        for skew in [False,True]:
            buy,sell=orders(w,skew)
            rows.append((w,skew,buy,sell,int((b.bid1_usdt<buy).sum()),int((b.ask1_usdt<sell).sum()),
                         len(b)*(int(buy>0)+int(sell>0))))
    pd.DataFrame(rows,columns='base_weight skew buy sell larger_bid larger_ask active_sides'.split()).to_csv('quotes.csv',index=False)


def main():
    manifest,records,journal=[],[],[]
    compare_books()
    for era,start,end in PERIODS:
        market={}
        for coin in COINS:
            frame=data(coin,start,end,manifest)
            market[coin]=(frame,detect(frame.close))
        for col,model in enumerate(MODELS):
            for bp,delay in [(7,15),(14,15),(14,60)]:
                key=(era,model,bp,delay)
                total=np.zeros(len(frame))
                ledger=[]
                skips=0
                for coin,(df,masks) in market.items():
                    eq,trades,missed=replay(df,masks[:,col],bp,delay)
                    records.append((*key,coin,*metrics(eq,trades,CAP,missed)))
                    total+=eq
                    ledger.extend(trades)
                    skips+=missed
                    journal.extend((*key,coin,*trade) for trade in trades)
                records.append((*key,'Mix',*metrics(total,ledger,1000,skips)))
    pd.DataFrame(manifest,columns=['archive','sha256']).to_csv('manifest.csv',index=False)
    cols='era rule bp delay coin '
    scores=pd.DataFrame(records,columns=(cols+'n net dd_pct no5 no5weeks missed').split())
    scores.to_csv('scores.csv',index=False,float_format='%.6f')
    pd.DataFrame(journal,columns=(cols+'signal entry exit pnl').split()).to_csv('journal.csv',index=False)
    mix=scores[scores.coin=='Mix']
    candidate=mix[mix.rule=='ordered']
    tbl=mix[mix.bp==14].pivot(index=['era','delay'],columns='rule',values='net')
    print('screen',bool((candidate.n>=30).all() and (candidate[['net','no5','no5weeks']]>0).all().all()
          and (tbl.ordered>tbl[['range','return']].max(axis=1)).all()))


if __name__=='__main__':
    main()
