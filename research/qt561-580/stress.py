"""Ex post sensitivity only. Recalculate every later weight from scratch."""
from review import read,path,pd

def run(a):
    rows=[]
    for cost,b in a[a.warm].groupby('cost'):
        for market in ('ALGO','DOT','mix'):
            d=b if market=='mix' else b[b.symbol==market]
            n=2 if market=='mix' else 1
            byday=d.groupby(d.start.dt.date).adaptive.sum()/n
            days=byday.nlargest(3).index
            for label,cut in [('days',days),*[(str(y),byday.index[byday.index.map(lambda t:t.year==y)]) for y in range(2022,2027)]]:
                g=d[~d.start.dt.date.isin(cut)]
                h=pd.DataFrame(path(g,n))
                rows.append(dict(cost=cost,symbol=market,removed=label,
                    dates='|'.join(map(str,days)) if label=='days' else '',
                    net=g.adaptive.sum()/n,k=h.k.iloc[-1],f=h.f.iloc[-1],
                    deployed=((h.weight>0)&(h.fills>0)).sum()))
    return pd.DataFrame(rows)

if __name__=='__main__':
    run(read()).to_csv('stress.csv',index=False,float_format='%.10g')
