from study import *
def detail():
 e,l=load()
 b=read('../v44/beta.csv').rename_axis('id').reset_index()
 b['included']=b.id.isin(e.id)
 f=read('../v44/f.err');b=b.merge(f,on='id',how='left',validate='1:1')
 b['reason']=np.where(b.included,'ok',np.where(b.marketflag<0,'beta',b.why.str.split().str[0].fillna('unresolved')))
 b['ended']=b['last']<'2026-11-30'
 assert len(b)==16568 and b.included.sum()==15127 and b.ended.eq(b.gone).all()
 print(b.groupby(['reason','ended']).size().unstack())
 guard();b.groupby(['block','band','reason','ended']).size().rename('n').to_csv('coverage.csv')
 known={'2024-06-25':['AGIXUSDT','OCEANUSDT'],'2024-12-09':['XEMUSDT','ORBSUSDT','LOOMUSDT'],'2025-11-14':['MYROUSDT','1000XUSDT']}
 q=b[b.c.isin(sum(known.values(),[]))].copy()
 assert all(i.c in known[i.last] for i in q.itertuples())
 q['pre5']=(pd.to_datetime(q['last'])-pd.to_datetime(q.day)).dt.days<5
 guard();q.groupby(['c','last']).agg(raw=('id','size'),covered=('included','sum'),under5=('pre5','sum')).to_csv('archive.csv')
 print('ended',b[b.included&b.gone].c.nunique(), 'gap',b[b.included&b.gap].c.nunique())
 print('near delist',b.assign(near=(pd.to_datetime(b['last'])-pd.to_datetime(b.day)).dt.days<5).groupby(['included','near']).size())
 print(b.groupby('band').included.agg(['size','sum']))
 x=l.merge(read('delay.csv'),on=['id','lag'],validate='m:1')
 x=x.merge(b[['id','vol','liq']],on='id',validate='m:1')
 guard();z=np.memmap('../v44/series',mode='r',dtype='<f8',shape=(16568,2,7201))
 guard();orig=pd.read_pickle('../v44/data')
 x=x.merge(orig[orig.h==120][['id','fee']],on='id',validate='m:1')
 ix=x.id.values;j=np.minimum(x.t,x.j).values
 exitprice=(x.fill+np.where(x.j<x.t,z[ix,0,j]/x.price,x.fill))*.5
 fr=(.5*(z[ix,1,j]+z[ix,1,x.t.values])-x.f0)/x.price
 x['gross']=x.amt*(1-exitprice);x['fund']=x.amt*fr
 x['turn']=x.amt*(1+exitprice)
 imp=x.vol*np.sqrt(100/x.liq)
 x['impact']=imp*x.turn*x.c
 x['fixed']=.001*x.turn*x.c
 x['spread']=(x.fee-.001-imp)*x.turn*x.c
 assert x.spread.min()>-1e-10
 np.testing.assert_allclose(x.gross+x.fund-x.impact-x.fixed-x.spread,x.pnl,atol=1e-9)
 np.testing.assert_allclose(x.amt*np.select([x.c==1,x.c==2,x.c==3],[x.ret,x.ret2,x.ret3]),x.pnl,atol=1e-9)
 x['entrybp']=(1-x.price)*10000
 x['fee_bp']=x.fee*10000
 rows=[]
 for seg in segs:
  for key,g in segment(x,seg).groupby(['b','c','lag','rule']):
   rows.append([*key,seg,len(g),*g[['gross','fund','fixed','spread','impact','turn','pnl']].sum(),g.entrybp.median(),g.fee_bp.median()])
 out=pd.DataFrame(rows,columns='b c lag rule seg n gross fund fixed spread impact turn pnl entrybp fee_bp'.split())
 guard();out.to_csv('costs.csv',index=False)
 print(out.query("b==1 and lag==0 and c==1 and seg in ('all','r3')").round(3).to_string(index=False))
 y=read('effects.csv')
 z=[]
 for key,g in y[y.field.isin(['coin','month'])].groupby(['b','c','seg','field']):
  i=g.loc[g.delta.idxmax()];j=g.loc[g.candidate.idxmax()]
  z.append([*key,len(g),(g.delta>0).sum(),i['name'],i.delta,i.omitDelta,j['name'],j.candidate,j.omitNet])
 guard();pd.DataFrame(z,columns='b c seg field count positive leader delta omitDelta best net omitNet'.split()).to_csv('concentration.csv',index=False)
if __name__=='__main__':detail()
