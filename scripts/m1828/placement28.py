from study28 import *
a=prepare()
t=base('tape')
q=t[(t.c==1)&(t['mode'].isin(['Z','F']))].merge(a,on=['b','id'])
rows=[]
for (period,mode),v in q.groupby(['period','mode']):
 for k in names:
  g=v[v[k]==1]
  rows.append([period,mode,k,g.taken.sum(),g.pnl.sum(),g.amt.sum()])
 for b,h in v.groupby('band'):
  rows.append([period,mode,'r'+str(b),h.taken.sum(),h.pnl.sum(),h.amt.sum()])
u=pd.DataFrame(rows,columns='period mode key filled net nominal'.split());save(u,'placement')
print(u[u.period>2024].pivot(index='key',columns=['period','mode'],values='net').round(2))
for y in [2025,2026]:
 for cost in [1,2,3]:
  for mode in ['R','F']:
   f=t[(t.c==cost)&(t['mode']==mode)].merge(a,on=['b','id'])
   np.testing.assert_allclose(f[f.year==y].pnl.sum(),read('random.csv').query("mode==@mode and c==@cost and name==@name",local_dict={'name':'y'+str(y)[2:],'mode':mode,'cost':cost})['mean'].iloc[0],atol=1e-8)
