"""Accounting and controls, GitHub #2555. All returns reflect the chosen cost run."""
from stat21 import read,guard,np,pd
guard()
x=read('tape.csv')
z=read('paths.csv')
assert len(x)==15127*16 and len(z)==80024
k=['b','s','c'];d=k+['mode']
assert not x.duplicated(d+['id']).any()
e=read('../v44/events18.csv',parse_dates=['day']).rename(columns={'block':'b'})
x=x.merge(e[['id','b','day','phase','L','L2','S','S2','gone']],on=['id','b'],validate='m:1')
assert len(x)==15127*16
x['ret']=np.where(x.s==1,np.where(x.c==1,x.L,x.L2),np.where(x.c==1,x.S,x.S2))
x['week']=x.day-pd.to_timedelta(x.day.dt.weekday,unit='D')
x['miss']=1-x.taken-x.full-x.blocked-x.other
assert x.miss.min()>-1e-8
x['quality']=x.amt*x.groupby(d+['day']).ret.transform('mean')
x['selection']=x.even*x.ret-x.quality
x['size_effect']=(x.amt-x.even)*x.ret
x['exit_effect']=x.pnl-x.amt*x.ret
x['turnover']=x.amt
x['days']=x.hours/24
x['nomdays']=x.capital/24
base=x[x['mode']=='A'][k+['id','taken','pnl']].rename(columns={'taken':'base_n','pnl':'base'})
x=x.merge(base,on=k+['id'],validate='m:1')
x['lost']=-(1-x.taken)*x.base
x['new']=(1-x.base_n)*x.pnl
x['shared']=x.base_n*(x.pnl-x.taken*x.base)
x['added']=(1-x.base_n)*x.taken
x['removed']=(1-x.taken)*x.base_n
assert np.allclose(x.lost+x.new+x.shared,x.pnl-x.base)
assert np.allclose(x.groupby(d+['day']).amt.sum(),x.groupby(d+['day']).even.sum())
assert np.allclose(x[x['mode']=='G'].amt,x[x['mode']=='G'].even)
x.groupby(k+['week','phase','mode']).pnl.sum().unstack().reset_index().to_csv('weekly.csv',index=False)
cols='taken pnl quality selection size_effect exit_effect turnover days nomdays full old blocked other miss forced added removed lost new shared'.split()
def table(x,keys):
 g=x.groupby(keys)
 r=g[cols].sum()
 r['signals']=g.size();r['mean']=g.ret.mean();r['mean_day']=x.groupby(keys+['day']).ret.mean().groupby(level=list(range(len(keys)))).mean()
 return r.reset_index()
q=pd.concat([table(x,d).assign(phase=0),table(x,d+['phase'])],ignore_index=True)
assert np.allclose(q.pnl,q.quality+q.selection+q.size_effect+q.exit_effect)
q.to_csv('attribution.csv',index=False,float_format='%.12g')
st=read('../m1811/decisions.csv',parse_dates=['day'])
pd.concat([table(x.merge(g[['day','stage']],on='day',validate='m:1'),d+['stage']).assign(h=h) for h,g in st.groupby('h')]).to_csv('breadth.csv',index=False,float_format='%.10g')
a=read('../v44/account_results.csv').query('rule==0').rename(columns={'block':'b','cost':'c'})
p=z[z['mode']=='A'].merge(a,on=k,validate='1:1')
assert len(p)==8
for i,j in zip('net n dd_x no5 no10_x both_x'.split(),'total trades dd_y no5w no10_y both_y'.split()):np.testing.assert_allclose(p[i],p[j],atol=1e-8)
o=read('../m1811/1/ledger18.csv').query('rule==0').rename(columns={'block':'b','cost':'c'})
r=x[(x['mode']=='A')&(x.taken>0)].merge(o,on=k+['id'],how='outer',validate='1:1')
assert not r.isna().any().any()
for t in ['amt','pnl']:np.testing.assert_allclose(r[t+'_x'],r[t+'_y'],atol=1e-9)
print('baseline',len(r))
u=z.groupby(d)[['net','dd','no5','no10','both','n']].mean().reset_index().merge(q[q.phase==0],on=d)
assert np.allclose(u.net,u.pnl) and np.allclose(u.n,u.taken)
u.to_csv('overview.csv',index=False,float_format='%.12g')
rows=[]
for keys,g in z.groupby(k):
 f=g[g['mode']=='R']
 assert len(f)==10000
 for field in ['net','no5','no10','both','dd']:
  y=f[field]
  rows.append([*keys,field,y.mean(),y.std(),*y.quantile([.025,.5,.975]),(y>0).mean(),*[(y<g[g['mode']==v][field].iloc[0]).mean() for v in 'AUG']])
pd.DataFrame(rows,columns=k+'metric avg sd p025 median p975 positive belowA belowU belowG'.split()).to_csv('random.csv',index=False)
print(u[d+['net','no5','no10','both','quality','selection','size_effect','exit_effect']].round(2).to_string(index=False))
