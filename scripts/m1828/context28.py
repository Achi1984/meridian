from study28 import *
def main():
 a=read('entries.csv',parse_dates=['week','day']).merge(read('../sector28/dominance.csv',parse_dates=['day']),on='day',validate='m:1')
 a['win']=a.pnl>0
 rows=[];binrows=[]
 for y,q in a.groupby('period'):
  for key in names:
   j=q[q[key]==1]
   rows.append([y,key,len(j),j.day.nunique(),j.pnl.sum(),j.pnl.mean(),j.win.mean()])
  for k in cols+['dom','domchange','btcdom_ret24']:
   x=q[k]
   binrows.append([y,k,x.count(),x.mean(),x.median(),q[q.win][k].mean(),q[~q.win][k].mean(),q.groupby('day')[k].mean().mean()])
 save(pd.DataFrame(rows,columns='period key count days pnl avg win'.split()),'groups')
 save(pd.DataFrame(binrows,columns='period feature n mean median winning losing equal_day'.split()),'environment')
 f=['dom','domchange','btcdom_ret24']
 a=a.set_index('week')
 x=boot(a[a.year==2025][f],2025,18281);y=boot(a[a.year==2026][f],2026,18282)
 rows=[test('2025-2026',key,x[:,j],y[:,j]) for j,key in enumerate(f)]
 for yr,g in [(2024,a[a.year<=2024]),(0,a[a.year>2024])]:
  v=boot(pd.concat([g[f].where(g.pnl>0,axis=0),g[f].where(g.pnl<0,axis=0)],axis=1),yr,18283+yr)
  rows.extend(test('win21_24' if yr else 'win25_26',key,v[:,j],v[:,j+len(f)]) for j,key in enumerate(f))
 r=pd.DataFrame(rows,columns='contrast feature n1 n0 mean1 mean0 diff lo hi p'.split())
 old=pd.concat([read('../m1827/'+k+'.csv')[['p']] for k in ['legacy','tests']])
 t=read('tests.csv')
 p=holm(np.r_[r.p,t.p,old.p])
 r['holm603']=p[:9];t['holm603']=p[9:133]
 save(r,'dominance');save(t,'inference')
 print(r.round(5).to_string(index=False))
 print(read('groups.csv').round(3).to_string(index=False))
 print(t[t.contrast.str.endswith('short')|t.contrast.str.endswith('long')].pivot(index='feature',columns='contrast',values='mean1').round(3))
 print(t[t.feature.isin(['accel24','pnl'])].round(6).to_string(index=False))
if __name__=='__main__':main()
