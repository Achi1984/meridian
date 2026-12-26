from prepare import *
from itertools import product
keys=['block','s','cost','rule']
def cut(q,y):
    w=y.groupby(q.week).sum()
    a=~q.week.isin(w[w>0].nlargest(5).index)
    t=~q.index.isin(y[y>0].nlargest(10).index)
    return y.sum(),y[a].sum(),y[t].sum(),y[a&t].sum()

def process():
    e=read('../v44/events18.csv',parse_dates=['day'])
    f=read('daily.csv',parse_dates=['day'])
    raw=read('features.csv',parse_dates=['day'])
    raw['b']=(raw.day.dt.year>=2024).astype(int)
    raw['bin']=pd.cut(raw.N,[0,1,3,9,np.inf],labels=['one','two3','four9','ten'])
    raw=raw.merge(f[['day','size']],on='day',how='left')
    raw.groupby(['b','bin'],observed=True).agg(original=('N','sum'),included=('size','sum'),days=('N','size'),covered=('size','count')).to_csv('coverage.csv')
    e=e.merge(f[['day','N','bin','group','stage']],on='day',validate='m:1')
    e['week']=e.day-pd.to_timedelta(e.day.dt.weekday,unit='D')
    l=read('ledger.csv')
    baseline=read('../m1811/1/ledger18.csv').query('rule==0')
    j=l[l.rule==0].merge(baseline,on=keys+['id'],how='outer',validate='1:1')
    assert len(j)==4258 and not j.isna().any().any()
    assert np.allclose(j.pnl_x,j.pnl_y) and np.allclose(j.amt_x,j.amt_y)
    l=l.merge(e[['id','block','day','week','phase','N','group']],on=['id','block'],validate='m:1')
    for num,name in enumerate(['single','cluster','wave'],1):assert (l[l.rule==num].group==name).all()
    assert l[l.rule==4].N.max()<=3
    a=read('accounts.csv').set_index(keys)
    ref=read('../v44/account_results.csv').query('rule==0').set_index(keys)
    results=[];weights=[]
    for b,s,c in product([0,1],[-1,1],[1,2]):
        u=l[(l.block==b)&(l.s==s)&(l.cost==c)]
        z=e[e.block==b]
        col=('S' if s<0 else 'L')+('2' if c==2 else '')
        for i in range(5):
            f[col+'_'+str(i)]=f.get(col+'_'+str(i),0.)
            f.loc[f.b==b,col+'_'+str(i)]=f.loc[f.b==b,'day'].map(u[u.rule==i].groupby('day').pnl.sum()).fillna(0)
        for phase in range(4):
            w=u if not phase else u[u.phase==phase]
            v=z if not phase else z[z.phase==phase]
            for i in range(5):
                h=w[w.rule==i]
                net=cut(h,h.pnl)
                dd=np.nan
                if phase==0:
                    g=a.loc[b,s,c,i]; dd=g.dd
                    assert len(h)==g.n and abs(net[0]-g.net)<1e-7
                    if i==0:np.testing.assert_allclose([*net,dd],ref.loc[(b,s,c,i),['total','no5w','no10','both','dd']],atol=1e-7)
                results.append([b,s,c,phase,i,len(h),*net,dd])
            for var in ['all','bin','group','stage']:
                groups=[('all',v)] if var=='all' else v.groupby(var)
                for name,h in groups:
                    n=h.day.nunique()
                    y=h[col]
                    for typ,ret in [('signal',y/len(h)),('day',y/h.groupby('day').id.transform('size')/n)]:
                        weights.append([b,s,c,phase,var,name,typ,len(h),n,*cut(h,ret)])
    guard()
    f.to_csv('panel.csv',index=False,float_format='%.15g')
    pd.DataFrame(results,columns='b s c phase rule trades net no5 no10 both dd'.split()).to_csv('results.csv',index=False)
    pd.DataFrame(weights,columns='b s c phase dimension category weight events days net no5 no10 both'.split()).to_csv('weights.csv',index=False)
    print('M13.44',len(j),'matched')
if __name__=='__main__':process()
