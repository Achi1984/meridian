from flags import *
from itertools import product
segs=['all','r0','r1','r2','r3','p1','p2','p3']
def cut(q):
 y=q.pnl;w=y.groupby(q.week).sum()
 a=~q.week.isin(w[w>0].nlargest(5).index)
 t=~q.index.isin(y[y>0].nlargest(10).index)
 return y.sum(),y[a].sum(),y[t].sum(),y[a&t].sum()
def segment(q,key):
 return q if key=='all' else q[q['band' if key[0]=='r' else 'phase']==int(key[-1])]
def load():
 e=events()
 e['month']=e.day.str.slice(0,7)
 e.day=pd.to_datetime(e.day)
 e['week']=e.day-pd.to_timedelta(e.day.dt.weekday,unit='D')
 x=read('ledger.csv').merge(e,on=['b','id'],validate='m:1')
 assert x[x.rule==1].yes.eq(1).all()
 base=read('../m1823/ledger.csv').query('hedge==0')
 z=x.query('lag==0 and c<3').merge(base,on=['b','c','id','rule'],how='outer',validate='1:1')
 assert not z[['pnl_x','amt_x','pnl_y','amt_y']].isna().any().any()
 for col in ['amt','pnl']:np.testing.assert_allclose(z[col+'_x'],z[col+'_y'],atol=1e-10)
 print('matched original',len(z))
 return e,x
def study():
 e,x=load()
 u=read('tape.csv').merge(e,on=['b','id'],validate='m:1')
 assert u.loc[u['mode'].isin(['A','Z']),'forced'].sum()==0; print('forced random trades',int(round(u.forced.sum()*10000)))
 p=read('paths.csv')
 a=read('accounts.csv').set_index(['lag','b','c','rule'])
 assert np.allclose(p[['r0','r1','r2','r3']].sum(axis=1),p.net)
 assert np.allclose(p[['p1','p2','p3']].sum(axis=1),p.net)
 results=[];cols=[];bridge=[];effects=[]
 for b in [0,1]:
  weeks=pd.date_range(*[('2021-11-29','2023-12-25'),('2024-01-01','2026-11-30')][b],freq='W-MON')
  mat={}
  def weekly(g):
   assert g.week.isin(weeks).all()
   return g.groupby('week').pnl.sum().reindex(weeks,fill_value=0).values
  def add(c,seg,name,one,zero):
   key=f'c{c}_{seg}_{name}';mat[key]=one-zero
   cols.append([b,c,seg,name,key,one.mean(),zero.mean()])
  for c in [1,2,3]:
   q=u[(u.b==b)&(u.c==c)]
   g=x[(x.b==b)&(x.c==c)]
   paths=p[(p.b==b)&(p.c==c)]
   for seg in segs:
    s=segment(q,seg);h=segment(g,seg)
    for mode,f,v in [('alpha','Z','A'),('random','F','R')]:
     cand=s[s['mode']==f].set_index('id');ctrl=s[s['mode']==v].set_index('id')
     for name,j in [(f,cand),(v,ctrl)]:
      expected=paths[paths['mode']==name]['net' if seg=='all' else seg].mean()
      assert abs(j.pnl.sum()-expected)<1e-6
     add(c,seg,mode,weekly(cand),np.zeros(len(weeks)))
     add(c,seg,mode+'Delta',weekly(cand),weekly(ctrl))
     if mode=='alpha':
      skip=ctrl.yes==0;old=ctrl.taken==1;new=cand.taken==1
      shared=old&new;other=old&~skip&~new;added=new&~old
      v1=[-ctrl.loc[skip,'pnl'].sum(),-ctrl.loc[other,'pnl'].sum(),cand.loc[added,'pnl'].sum(),(cand.pnl-ctrl.pnl)[shared].sum()]
      assert abs(sum(v1)-cand.pnl.sum()+ctrl.pnl.sum())<1e-7
      bridge.append([b,c,seg,*(w.sum() for w in [skip&old,other,added,shared]),*v1,sum(v1)])
    for lag in [0,1,5,15]:
     y=h[h.lag==lag]
     ca=y[y.rule==1];co=y[y.rule==0]
     if lag:add(c,seg,'lag'+str(lag),weekly(ca),weekly(co))
     for i,j in enumerate([co,ca]):
      ret=cut(j);dd=np.nan
      if seg=='all':
       ref=a.loc[(lag,b,c,i)]
       assert abs(ref.net-ret[0])<1e-7 and len(j)==ref.n
       dd=ref.dd
      results.append([b,c,seg,lag,i,len(j),*ret,dd])
     if lag==0:
      for field in ['coin','month','gone','gap']:
       w=y.groupby([field,'rule']).pnl.sum().unstack().reindex(columns=[0,1],fill_value=0).fillna(0)
       for key,left,right in w.itertuples():
        effects.append([b,c,seg,field,key,left,right,right-left,ca.pnl.sum()-right,(ca.pnl.sum()-co.pnl.sum())-(right-left)])
  guard();pd.DataFrame(mat,index=weeks).to_csv('weekly%d.csv'%b,index_label='week',float_format='%.15g')
 for rows,names,fn in [(cols,'b c seg test key mean1 mean0','meta'),(results,'b c seg lag rule trades net no5 no10 both dd','results'),(bridge,'b c seg veto lost added shared direct displaced new size delta','bridge'),(effects,'b c seg field name base candidate delta omitNet omitDelta','effects')]:
  guard();pd.DataFrame(rows,columns=names.split()).to_csv(fn+'.csv',index=False,float_format='%.14g')
if __name__=='__main__':study()
