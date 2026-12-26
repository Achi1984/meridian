from study27 import *
x=read('paths.csv')
o=[]
for key,q in x.groupby(['period','phase','band']):
 o.append([*key,len(q),q.pnl.sum(),q.pnl.mean(),q.peak.sum(),q.giveback.sum(),q.half.sum(),q.stop.sum()])
save(pd.DataFrame(o,columns='period phase band n net avg peak giveback partials stops'.split()),'matrix')
y=x.groupby(['period','monthkey']).agg(n=('id','size'),net=('pnl','sum'),peak=('peak','sum'),giveback=('giveback','sum'),fund=('fund','sum'))
save(y.reset_index(),'months')
z=x[x.period>2024].groupby(['phase','band','period']).pnl.sum().unstack()
print(z.round(2))
print(x.groupby('period')[['win','under_h','held_h','vol','dispersion','lead','funding','oi','breadth','rotation','btc']].mean().round(5).T)
print(x.groupby(['period','reason']).pnl.agg(['size','sum']).round(2))
