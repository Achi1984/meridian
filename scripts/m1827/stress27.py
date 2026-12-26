from study27 import *
from year26 import stress
def main():
 l=base('ledger').merge(base('events'),on=['b','id'])
 l.day=pd.to_datetime(l.day);l['year']=l.day.dt.year;l['month']=l.day.dt.strftime('%Y-%m')
 l['week']=l.day.dt.to_period('W').dt.start_time
 l['period']=l.year.clip(lower=2024)
 rows=[];sens=[]
 for (y,c,lag,rule),q in l.groupby(['period','c','lag','rule']):
  rows.append([y,c,lag,rule,*stress(q)])
  for f in ['coin','month','gone','near5','path','phase','band']:
   g=q.groupby(f).pnl.agg(['size','sum'])
   if f in ['coin','month']:g=g.loc[[g['sum'].idxmax()]]
   for k,v in g.iterrows():sens.append([y,c,lag,rule,f,k,int(v['size']),v['sum'],q.pnl.sum()-v['sum']])
 t=pd.DataFrame(rows,columns='period c lag rule n net no5 no10 both'.split())
 save(t,'stress')
 save(pd.DataFrame(sens,columns='period c lag rule field key n net omit'.split()),'concentration')
 v=read('random/years.csv')
 ref=read('../m1826/random_years.csv')
 assert len(v)==60000
 out=[]
 for (c,m),g in v.groupby(['c','mode']):
  assert g.run.nunique()==10000
  for i in [25,26]:
   r=ref[(ref.c==c)&(ref['mode']==m)&(ref.year==2000+i)].iloc[0]
   np.testing.assert_allclose(g[['y'+str(i),'n'+str(i)]].mean(),[r.pnl,r.taken],atol=1e-8)
  for col in ['y25','y26','b25','b26','diff','bothdiff']:
   x=g.y25-g.y26 if col=='diff' else g.b25-g.b26 if col=='bothdiff' else g[col]
   out.append([c,m,col,x.mean(),x.median(),*x.quantile([.025,.975]),(x>0).mean()])
 a=pd.DataFrame(out,columns='c mode name mean median lo hi positive'.split());save(a,'random')
 print(a.query("c==1 and mode=='F'").round(3))
 print(t.query("period>=2025 and (lag==0 or lag==15) and rule==1").round(3))
 print(read('concentration.csv').query("period>=2025 and c==1 and rule==1 and lag==0 and field in ['month','coin','band','phase']").round(3).to_string(index=False))
if __name__=='__main__':main()
