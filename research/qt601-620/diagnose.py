"""Descriptive only. No omitted record is used to tune the rule."""
from compare620 import pd,account

def run():
    a=pd.read_csv('ledger.csv',parse_dates=['start'])
    a['delta']=a.stop-a.base
    rows=[]
    for (s,k),g in a.groupby(['symbol','cost']):
        early=g[(g.share>0)&(g.minutes<120)]
        best=early.loc[early.delta.idxmax()]
        rows.append(dict(symbol=s,cost=k,n=len(early),better=(early.delta>0).sum(),
          equal=(early.delta==0).sum(),best=best.start,max_delta=best.delta,
          without_best=g.delta.sum()-best.delta,failed_fills=((g.share>0)&g.failed).sum(),
          failed_pnl=g[g.failed].base.sum()))
    effects=pd.DataFrame(rows)
    effects.to_csv('effects.csv',index=False,float_format='%.10g')
    mix=a[a.symbol.isin(['ALGO','DOT'])].copy()
    mix['limit']=mix.share.where(mix.share>0)
    common=effects.query("cost==1 and symbol in ['ALGO','DOT']").best.unique()
    if len(common)!=1:
        raise ValueError('common event not found')
    out=[]
    for k,g in mix.groupby('cost'):
        for arm in ['base','stop']:
            x=g[g.start!=common[0]]
            out.append(dict(cost=k,arm=arm,**account(x.assign(maker=x[arm]),2)))
    pd.DataFrame(out).to_csv('omit.csv',index=False,float_format='%.10g')

if __name__=='__main__':
    run()
