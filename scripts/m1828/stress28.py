from study28 import *
from year26 import stress
def run():
 a=prepare()
 rows=[];sens=[];risks=[]
 for folder in ['audited25','long28']:
  z=account(a,folder)
  for (period,s,c,lag,rule),q in z.groupby(['period','s','c','lag','rule']):
   if s>0 and rule==0:continue
   rows.append([period,s,c,lag,rule,*stress(q),q.pnl.mean(),q.amt.mean(),(q.pnl>0).mean(),q[q.common].pnl.sum(),q.common.sum()])
   for f in ['band','month','coin','gone','path','near5']:
    g=q.groupby(f).pnl.agg(['size','sum'])
    if f in ['month','coin']:g=g.loc[[g['sum'].idxmax()]]
    for k,j in g.iterrows():sens.append([period,s,c,lag,rule,f,k,j['size'],j['sum'],q.pnl.sum()-j['sum']])
  w=read('../'+folder+'/delay.csv')
  v=w.merge(a[a.yes==1],on='id',validate='m:1')
  side=-1 if folder=='audited25' else 1
  for (lag,period),q in v.groupby(['lag','period']):
   for c in [1,2,3]:
    r=q['ret'+('' if c==1 else str(c))]/(q.stop+q.fee*c*(2-side*q.stop))
    for k in names:
     j=q[q[k]==1].copy();j['pnl']=r.loc[j.index]
     agg=j.groupby('day').pnl.mean()
     risks.append([side,lag,period,c,k,len(j),len(agg),r.loc[j.index].mean(),agg.mean()])
 t=pd.DataFrame(rows,columns='period side c lag rule n net no5 no10 both avg amt win common common_n'.split())
 save(t,'stress')
 save(pd.DataFrame(sens,columns='period side c lag rule field key n net omit'.split()),'concentration')
 save(pd.DataFrame(risks,columns='side lag period c key signals days equal_signal equal_day'.split()),'direction')
 print(t.query('c==1 and lag==0').round(3).to_string(index=False))
 r=read('random/years.csv');assert len(r)==60000
 out=[]
 for (c,m),g in r.groupby(['c','mode']):
  assert g.run.nunique()==10000
  for f in ['y25','y26','b25','b26','diff','bothdiff']:
   x=g.y25-g.y26 if f=='diff' else g.b25-g.b26 if f=='bothdiff' else g[f]
   out.append([c,m,f,x.mean(),x.median(),*x.quantile([.025,.975]),(x>0).mean()])
 u=pd.DataFrame(out,columns='c mode name mean median lo hi positive'.split());save(u,'random')
 print(u.query("c==1 and mode=='F'").round(3))
if __name__=='__main__':run()
