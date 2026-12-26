from analysis26 import *
def split():
 l=base('ledger').merge(base('events'),on=['b','id'])
 l['month']=l.day.str[:7]
 l['year']=l.day.str[:4]
 costs=base('costs')
 a=base('results').query("seg=='all' and rule==1").copy()
 q=base('random').query("kind=='candidate' and metric=='both'")[['b','c','avg','positive']]
 a=a.merge(q,on=['b','c'])
 a.loc[a.lag!=0,['avg','positive']]=np.nan
 save(a,'stress')
 rows=[];parts=[];leaves=[]
 for (c,lag),u in l.query('rule==1').groupby(['c','lag']):
  sums=costs[(costs.c==c)&(costs.lag==lag)&(costs.rule==1)&(costs.seg=='all')].set_index('b')
  sums=sums.drop(columns='seg');d=sums.loc[1]-sums.loc[0]
  assert abs(d.gross+d.fund-d.fixed-d.spread-d.impact-d.pnl)<1e-8
  parts.append([c,lag,d.gross,d.fund,-d.fixed,-d.spread,-d.impact,d.pnl])
  for f in ('phase','band'):
   for k,v in u.groupby(f):
    g=v.groupby('b').pnl.agg(['size','sum','mean'])
    early,late=g.loc[0],g.loc[1]
    qty=(late['size']-early['size'])*(late['mean']+early['mean'])/2
    eff=(late['mean']-early['mean'])*(late['size']+early['size'])/2
    assert abs(qty+eff-late['sum']+early['sum'])<1e-8
    rows.append([c,lag,f,k,*early,*late,qty,eff])
  for b,v in u.groupby('b'):
   for f in ('coin','month','year','gone','near5','path'):
    g=v.groupby(f).pnl.agg(['size','sum','mean'])
    for k,j in g.iterrows():leaves.append([c,lag,b,f,k,int(j['size']),j['mean'],j['sum'],v.pnl.sum()-j['sum']])
 save(pd.DataFrame(parts,columns='c lag gross fund fixed spread impact net'.split()),'costchange')
 save(pd.DataFrame(rows,columns='c lag field key n0 net0 avg0 n1 net1 avg1 count_effect per_trade_effect'.split()),'mix')
 f=pd.DataFrame(leaves,columns='c lag b field key n avg net omit'.split())
 save(f[f.field!='coin'],'calendar')
 save(f.loc[f.groupby(['c','lag','b','field']).net.idxmax()],'best')
 print(f.query("c==1 and lag==0 and field in ['year','gone','near5']").round(3).to_string(index=False))
 print(read('mix.csv').head(7).round(3).to_string(index=False))
 print(read('best.csv').query("c==1 and lag==0 and field in ['coin','month']").round(3).to_string(index=False))
if __name__=='__main__':split()
