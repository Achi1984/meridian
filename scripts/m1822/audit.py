"""Descriptive cross-checks, no further hypothesis tests or rule changes."""
from panels import *
guard()
f=read('panel.csv',parse_dates=['day'])
guard()
p=pd.read_pickle('../v44/x')[['BTCUSDT','ETHUSDT']]
relative=p.pct_change(fill_method=None)
v=(relative.ETHUSDT-relative.BTCUSDT).diff().shift()
delta=f.day.map(v)-f.lead
assert delta.notna().all() and delta.abs().max()<1e-10
print('daily lead',len(delta),delta.abs().max())
t=read('tests.csv')
a=read('results.csv')
for i in t.itertuples():
    g=f[f.b==i.b]
    if i.phase:g=g[g.phase==i.phase]
    y=g[('S' if i.s<0 else 'L')+('2' if i.c==2 else '')]
    if i.test=='slope':ans=np.polyfit(np.log2(g.N),y,1)[0]
    elif i.test=='weights':ans=y.mean()-np.average(y,weights=g['size'])
    elif i.test=='crowded':ans=y[g.N>3].mean()-y[g.N<=3].mean()
    elif i.test=='extreme':ans=y[g.N>=10].mean()-y[g.N==1].mean()
    elif i.test in ['single','cluster','wave','pause']:
        z=a[(a.b==i.b)&(a.s==i.s)&(a.c==i.c)&(a.phase==i.phase)].set_index('rule')
        ans=(z.at[['base','single','cluster','wave','pause'].index(i.test),'net']-z.at[0,'net'])/[109,153][i.b]
    else:
        z={'burst':g.N-g.prev6,'corr':g.paircorr-.70,'breadth':g.B-.5}.get(i.test,g.get(i.test))
        good=z>=0 if i.test=='corr' else z>0
        ans=y[good].mean()-y[~good & z.notna()].mean()
    np.testing.assert_allclose(ans,i.value,atol=1e-10)
print('direct estimates',len(t))
e=read('../v44/events18.csv',parse_dates=['day']).merge(f[['day','lead']],on='day',validate='m:1')
e['week']=e.day-pd.to_timedelta(e.day.dt.weekday,unit='D')
rows=[]
for (b,positive),h in e.groupby(['block',e.lead>0]):
    for c in ['S','S2','L','L2']:
        n=h.day.nunique()
        rows.append([b,positive,c,n,len(h),h[c].mean(),*cut(h,h[c]/h.groupby('day').id.transform('size')/n)])
q=pd.DataFrame(rows,columns='b rising side days events pooled daily no5 no10 both'.split())
guard();q.to_csv('lead.csv',index=False)
print(q[q.side.str.startswith('S')].round(6).to_string(index=False))
