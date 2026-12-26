from analysis26 import *
def stress(q):
 p=q.pnl
 s=p.groupby(q.week).sum()
 z=q.week.isin(s[s>0].nlargest(5).index)
 y=q.index.isin(p[p>0].nlargest(10).index)
 return [len(q),p.sum(),p[~z].sum(),p[~y].sum(),p[~z&~y].sum()]
def years():
 e=base('events')
 e['year']=e.day.str[:4]
 e['week']=pd.to_datetime(e.day).dt.to_period('W').dt.start_time
 l=base('ledger').merge(e,on=['b','id'])
 late=l.query('b==1')
 rows=[]
 for (c,lag,rule),u in late.groupby(['c','lag','rule']):
  for y in ['2024','2025','2026']:rows.append([c,lag,rule,y,*stress(u[u.year!=y])])
 save(pd.DataFrame(rows,columns='c lag rule removed n net no5 no10 both'.split()),'omit_year')
 q=l.query('rule==1 and lag==0')
 rows=[]
 for k,u in q.groupby(['year','c']):
  for f in ['band','phase','total']:
   for j,v in (u.groupby(f) if f!='total' else [(0,u)]):
    rows.append([*k,f,j,*stress(v),v.pnl.mean(),(v.pnl>0).mean(),v.pnl.sum()/v.amt.sum()])
 save(pd.DataFrame(rows,columns='year c field key n net no5 no10 both per_trade win yield_net'.split()),'years')
 t=base('tape')
 t=t[(t.b==1)&(t['mode'].isin(['F','R']))].merge(e[['id','year']],on='id',validate='m:1')
 save(t.groupby(['c','mode','year'])[['taken','pnl']].sum().reset_index(),'random_years')
 print(read('years.csv').query("c==1 and (field=='total' or field=='band' and key==3)").round(3).to_string(index=False))
 print(read('omit_year.csv').query("removed==2025 and lag==0").round(3).to_string(index=False))
 print(read('random_years.csv').query("c==1").round(3).to_string(index=False))
if __name__=='__main__':years()
