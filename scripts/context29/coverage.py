from context import *
q=read('data.csv').merge(read('../audited25/events.csv'),on='id',validate='m:1')
q['year']=q.day.str[:4]
book=read('../audited25/ledger.csv').query('rule==1 and lag==0 and c==1')
q['book']=q.id.isin(book.id)
rows=[]
for nm,x in [('all',q),('candidate',q[q.yes==1]),('booked',q[q.book])]:
 for k,v in x.groupby(['year','h']):
  rows.append([nm,*k,len(v),*(v[f].count() for f in ('volume','funding','oi','liq')),v.dropna(subset=['liq']).day.nunique()])
save(pd.DataFrame(rows,columns='group year h n volume funding oi liq liq_days'.split()),'coverage.csv')
print(q.query('volume!=volume')[['id','day','coin']].drop_duplicates())
print(q.query('book').groupby('h')[['volume','funding','oi','liq']].count())
