"""Reconcile PnL at simultaneous filled starts to connected-group Kelly."""
from compare640 import data,pd,path,select
from portfolio500 import cluster

def run():
    x=data()
    x=x[x.symbol.isin(['ALGO','DOT'])]
    out=[]
    for cost,b in x.groupby('cost'):
        for arm in ['base','dot','strong']:
            g=select(b,arm)
            events=pd.DataFrame(cluster(g))
            h=pd.DataFrame(path(g,2))
            h['group']=h.index+1
            h['size']=h.weight*(1000+h.k.shift(fill_value=0).clip(upper=0))
            z=events.merge(h[['group','size','weight']],on='group',validate='many_to_one')
            z['result']=z.pnl*z['size']/2000
            if abs(z.result.sum()-h.k.iloc[-1])>1e-7:
                raise ValueError('reconciliation')
            for t,d in z[z.filled==1].groupby('start'):
                if len(d)==2:
                    out.append(dict(cost=cost,arm=arm,start=t,weight=d.weight.iloc[0],
                        nominal=d.pnl.sum()/2,kelly=d.result.sum()))
    pd.DataFrame(out).to_csv('joint.csv',index=False,float_format='%.10g')

if __name__=='__main__':
    run()
