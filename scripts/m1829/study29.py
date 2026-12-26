from make29 import *
from year26 import stress
patterns=['none','bounce','sell','weak','control','all']
def data29():
 a=panel().merge(base('rates'),on='id',validate='m:1').merge(read('../v44/beta.csv').rename_axis('id').reset_index()[['id','stop','rk']],on='id',validate='m:1')
 a=a.merge(base('delay').query('lag==0')[['id','ret','ret2','ret3']],on='id',validate='m:1')
 a=a.merge(read('../context29/data.csv'),on=['id','h'],validate='1:1')
 assert len(a)==76390
 for c in (1,2,3):
  a['R'+str(c)]=a['ret'+('' if c==1 else str(c))]/(a.stop+c*a.fee*(2+a.stop))
 return a
def segment(v,k):
 return v[v.weak] if k=='weak' else v if k=='all' else v[v.label==k]
def info(a):
 v=a[a.recovery].copy()
 save(v.groupby(['b','yes','h','label']).size().rename('n').reset_index(),'counts')
 v=v[v.label!='missing']
 rows=[];env=[];groups=[]
 for rule in [0,1]:
  z=v if not rule else v[v.yes==1]
  for (b,h),q in z.groupby(['b','h']):
   for k in patterns:
    g=segment(q,k)
    d=g.groupby('day')[['R1','R2','R3']].mean()
    rows.append([rule,b,h,k,len(g),len(d),g.ret.mean(),g.R1.mean(),*d.mean(),g.R1.gt(0).mean()])
    if rule==1:
     for field in ['volume','funding','oi','liq','breadth','accel','score','coinret','prev']:
      t=g.dropna(subset=[field])
      env.append([b,h,k,field,len(t),t.day.nunique(),t[field].mean(),t[field].median(),t[field].corr(t.R1) if t[field].nunique()>1 else np.nan])
    for f in ['year','phase','band']:
     for j,w in g.groupby(f):
      groups.append([rule,b,h,k,f,j,len(w),w.day.nunique(),w.R1.mean(),w.groupby('day').R1.mean().mean()])
 save(pd.DataFrame(rows,columns='rule b h label signals days ret signal_R day_R day_R2 day_R3 positive'.split()),'unlimited')
 save(pd.DataFrame(env,columns='b h label field n days avg median corr_R'.split()),'context')
 save(pd.DataFrame(groups,columns='rule b h label field key n days signal_R day_R'.split()),'unlimited_groups')
def accounts(a):
 e=a[a.h==24]
 l=read('ledger.csv')
 pd.testing.assert_frame_equal(l[l.how==0].drop(columns='how'),base('ledger'))
 q=l.merge(e[['id','coin','b','day','week','year','phase','band','label','recovery','gone','near5','path']],on=['id','b'],validate='m:1')
 q['month']=q.day.dt.strftime('%Y-%m')
 r=read('accounts.csv').set_index(['how','lag','b','c','rule'])
 rows=[];groups=[];bridge=[]
 for keys,g in q.groupby(['how','lag','b','c','rule']):
  n,net,*v=stress(g);ref=r.loc[keys]
  assert n==ref.n and abs(net-ref.net)<1e-8
  rows.append([*keys,n,net,*v,ref.dd,g.amt.mean(),g.pnl.gt(0).mean()])
  for f in ['year','phase','band','label','recovery','coin','month','gone','near5','path']:
   if f in ['month','coin']:
    x=g.groupby(f).pnl.sum();k=x.idxmax();groups.append([*keys,f,k,(g[f]==k).sum(),x.max(),net-x.max()]);continue
   for k,x in g.groupby(f):groups.append([*keys,f,k,len(x),x.pnl.sum(),net-x.pnl.sum()])
 for (b,c,lag,rule),g in q.groupby(['b','c','lag','rule']):
  old=g[g.how==0]
  for m in [1,2]:
   u=g[g.how==m].merge(old[['id','pnl','recovery']],on='id',how='outer',suffixes=['','0'])
   u['delta']=u.pnl.fillna(0)-u.pnl0.fillna(0)
   u['stage']=np.select([u.pnl.isna(),u.pnl0.isna()],['lost','added'],'shared')
   u['during']=np.where(u.pnl.isna(),u.recovery0,u.recovery)
   for (k,t),x in u.groupby(['stage','during']):bridge.append([b,c,lag,rule,m,k,t,len(x),x.delta.sum()])
 save(pd.DataFrame(rows,columns='how lag b c rule n net no5 no10 both dd avg_amt win'.split()),'performance')
 save(pd.DataFrame(groups,columns='how lag b c rule field key n net omit'.split()),'contributions')
 save(pd.DataFrame(bridge,columns='b c lag rule how stage recovery n delta'.split()),'bridge')
if __name__=='__main__':
 a=data29();accounts(a);info(a)
