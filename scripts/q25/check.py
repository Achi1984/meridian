from quotes import *
a=read('fills.csv')
g=read('grid.csv')
q=read('../m1824/micro.csv')
l=read('../m1823/ledger.csv').query('hedge==0 and c==1 and rule==1')
d=legs()
assert len(a)==len(d) and a.id.nunique()==80
p=a.merge(d,on=['id','leg'],validate='1:1')
for col in ('quantity','fee','reference','ms'):np.testing.assert_allclose(p[col+'_x'],p[col+'_y'],rtol=1e-12,atol=1e-12)
assert a.loc[a.dt.notna(),'dt'].between(0,59999).all()
a['sign']=np.where(a.leg.eq('entry'),1.,-1.)
a['modeled']=a.quantity*a.reference*(a.fee-.001)
for k in ['vwap','worst']:
    a[k+'_gap']=(a.reference-a[k])*a.sign
    a[k+'_bp']=1e4*a[k+'_gap']/a.reference
    a[k+'_extra']=(a.quantity*(a[k+'_gap']+.001*(a[k]-a.reference))-a.modeled).clip(lower=0)
assert ((a.worst_extra>=a.vwap_extra-1e-8)|a.vwap.isna()).all()
b=a.groupby('id').agg(legs=('leg','size'),done=('dt','count'),last_ms=('dt','max'),vwap_extra=('vwap_extra','sum'),worst_extra=('worst_extra','sum'),model_usdt=('modeled','sum')).reset_index()
b.loc[b.legs!=b.done,['vwap_extra','worst_extra']]=np.nan
m=q[['id','b','band','c','day','amt','open','St','Sj','bid','ticker_dt','bid_usdt','roll_bp','impact_bp','prior_1m']].merge(b,on='id',validate='1:1').merge(l[['id','pnl']],on='id',validate='1:1').merge(g[['id','rounded','step','odd']],on='id',validate='1:1')
m['vwap_net']=m.pnl-m.vwap_extra
m['worst_net']=m.pnl-m.worst_extra
m['fits']=((m.amt/m.open)<=m.bid_usdt/m.bid).where(m.ticker_dt<60000)
m['quote_extra']=(m.amt*((1-m.bid/m.open)*.999-(m.roll_bp+m.impact_bp)/10000)).clip(lower=0).where(m.fits.eq(True))
m['depth_1pct_share']=100*m.amt/m.prior_1m
guard();m.sort_values('id').to_csv('execution.csv',index=False)
print('totals',len(m),len(a),a.status.value_counts().to_dict(), a.groupby('leg').dt.agg(['size','count','median','max']))
print('latency',a.dt.median(),a.dt.quantile(.95),'bp',a.worst_bp.max(),a.vwap_bp.max(), 'cost beyond', (a.vwap_extra>0).sum(),(a.worst_extra>0).sum())
print('missing',a.loc[a.dt.isna(),['id','coin','leg','day','status','prints','volume','quantity']].to_string(index=False))
z=m.dropna(subset=['vwap_net'])
cols=['pnl','vwap_net','worst_net','vwap_extra','worst_extra','model_usdt']
print('matched',len(z),z[cols].sum().round(4),z.groupby(['b','band'])[cols].sum().round(3))
print('quote',m.fits.value_counts(),m.quote_extra.sum(),m.quote_extra.max(),(m.quote_extra>0).sum())
print('depth',m.depth_1pct_share.describe())
print('grid',m.rounded.count(),m.rounded.min(),(m.amt-m.rounded).sum(),m.odd.sum(),(m.odd.eq(1)&(m.Sj<m.St)).sum(),(m.Sj<m.St).sum())
