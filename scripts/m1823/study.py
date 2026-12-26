from prepare import *
from itertools import product
def cut(q,y):
    w=y.groupby(q.week).sum()
    a=~q.week.isin(w[w>0].nlargest(5).index)
    t=~q.index.isin(y[y>0].nlargest(10).index)
    return y.sum(),y[a].sum(),y[t].sum(),y[a&t].sum()

def main():
    e=build().rename(columns={'block':'b'}).merge(read('squeeze.csv'),on='id',validate='1:1')
    assert len(e)==15127
    e.day=pd.to_datetime(e.day)
    e['week']=e.day-pd.to_timedelta(e.day.dt.weekday,unit='D')
    e['impulse']=np.select([(e.db<0)&(e.de>0),e.db<0,e.de>0],['both','btcDown','ethUp'],default='other')
    e['sign']=np.select([(e.btc<0)&(e.eth>0),(e.btc<0),(e.eth>0)],['opposite','bothDown','bothUp'],default='rest')
    e['reversal']=(e.alt24>0)&(e.altprev<0)
    e['squeeze']=((e.F<0)&(e.oi>0)).where(e.oi.notna()&e.F.notna())
    e['liqrise']=(e.liq>0).where(e.liq.notna())
    e['rot']=e.rotation>0
    e['year']=e.day.dt.year
    e['conflict']=e.day.between('2024-10-24','2024-10-28')
    e['common']=(e.btc+e.eth)/2
    e['relative']=e.alt24-e.common
    metrics='btc eth rotation alt24 raw1 raw24 raw120 hit oi F'.split()
    other='db de altprev common relative funding liq S S2'.split()
    daily=e.groupby(['b','day','week','yes'])[metrics+other].mean().reset_index()
    daily.to_csv('diagnostics.csv',index=False)
    rows=[]
    for field in ['impulse','sign','reversal','squeeze','liqrise','rot','marketflag','year','gone','conflict']:
        for (b,key,yes),q in e.groupby(['b',field,'yes']):
            v=q.groupby('day')[['S','S2','raw24','raw120','hit','alt24']].mean()
            rows.append([b,field,key,yes,len(q),len(v),q.S.mean(),*v.mean().values])
    pd.DataFrame(rows,columns='b field group yes events days pooled daily daily2 raw24 raw120 hit alt24'.split()).to_csv('context_groups.csv',index=False)
    l=read('ledger.csv')
    a=read('accounts.csv').set_index(['hedge','b','c','rule'])
    prev=read('../m1822/ledger.csv').query('s==-1 and rule==0').rename(columns={'block':'b','cost':'c'})
    z=l.query('hedge==0 and rule==0').merge(prev,how='outer',on=['id','b','c'],validate='1:1')
    assert not z.isna().any().any()
    for col in ['amt','pnl']:np.testing.assert_allclose(z[col+'_x'],z[col+'_y'],atol=1e-10)
    print('matched baseline',len(z))
    v=read('all.csv').merge(e,on='id',validate='m:1')
    assert len(v)==15127*6
    v['beta']=np.select([v.hedge==1,v.hedge==2],[v.solo1,v.solo2],default=0.)
    v['base']=np.where(v.c_x==1,v.S,v.S2)
    v['alt']=v.base/(1+v.beta.abs())
    v['overlay']=(v.beta*(v.anchor-v.fin)-v.beta.abs()*v.fee)/(1+v.beta.abs())
    assert np.allclose(v.ret,v.alt+v.overlay,atol=1e-12)
    v=v.rename(columns={'c_x':'cost'})
    l=l.merge(v[['id','b','hedge','cost','week','day','band','phase','yes','ret','beta','conflict']],left_on=['id','b','hedge','c'],right_on=['id','b','hedge','cost'],validate='m:1')
    assert l[l.rule==1].yes.eq(1).all()
    l['gross']=l.amt*(1+l.beta.abs())
    assert l.gross.max()<100.000001
    print('forced differences',(~np.isclose(l.gross*l.ret,l.pnl,atol=1e-9)).sum())
    l.groupby(['b','hedge','c','rule','conflict']).agg(n=('id','size'),pnl=('pnl','sum')).to_csv('impact.csv')
    stats=[];acc=[];contr=[];mats=[{},{}];meta=[]
    for b in [0,1]:
        weeks=pd.date_range(*[('2021-11-29','2023-12-25'),('2024-01-01','2026-11-30')][b],freq='W-MON')
        def agg(q,y):
            assert q.week.isin(weeks).all()
            return y.groupby(q.week).sum().reindex(weeks,fill_value=0).values
        def append(k,one,two,account=False):
            i=len(mats[b])//4
            active=(one[0]!=two[0]).sum() if account else min((one[1]>0).sum(),(two[1]>0).sum())
            meta.append([b,i,*k,int(one[1].sum()),int(two[1].sum()),active])
            for j,u in enumerate([*one,*two]):mats[b][str(i)+'_'+str(j)]=u
        def pair(q,y):
            return agg(q,y),agg(q,y*0+1)
        for h,c in product(range(3),[1,2]):
            x=v[(v.b==b)&(v.hedge==h)&(v.cost==c)]
            f=l[(l.b==b)&(l.hedge==h)&(l.c==c)]
            for seg in ['all','r0','r1','r2','r3','p1','p2','p3']:
                def part(df):
                    return df if seg=='all' else df[df['band' if seg[0]=='r' else 'phase']==int(seg[1])]
                q=part(x);y=part(f)
                byday=q.groupby(['day','week','yes'])[['ret','alt','overlay','base']].mean().reset_index()
                for w,df in [('signal',q),('day',byday)]:
                    a1=df[df.yes==1];a0=df[df.yes==0]
                    append([h,c,seg,w],pair(a1,a1.ret),pair(a0,a0.ret))
                for yes,g in q.groupby('yes'):
                    n=g.day.nunique()
                    for w,yield_ in [('signal',g.ret/len(g)),('day',g.ret/g.groupby('day').id.transform('size')/n)]:
                        stats.append([b,h,c,seg,w,yes,len(g),n,*cut(g,yield_)])
                if seg=='all':
                    for yes,g in byday.groupby('yes'):
                        contr.append([b,h,c,yes,len(g),*g[['base','alt','overlay','ret']].mean()])
                paths=[]
                for rule in [0,1]:
                    g=y[y.rule==rule]
                    net=cut(g,g.pnl)
                    dd=np.nan
                    if seg=='all':
                        r=a.loc[h,b,c,rule]
                        assert abs(net[0]-r.net)<1e-7 and r.n==len(g)
                        dd=r.dd
                    acc.append([b,h,c,seg,rule,len(g),*net,dd])
                    paths.append((agg(g,g.pnl),np.ones(len(weeks))))
                append([h,c,seg,'difference'],paths[1],paths[0],True)
                if seg=='all':append([h,c,seg,'profit'],paths[1],(np.zeros(len(weeks)),np.ones(len(weeks))),True)
        for metric in metrics:
            g=daily[(daily.b==b)&daily[metric].notna()]
            a1=g[g.yes==1];a0=g[g.yes==0]
            append([-1,0,'all',metric],pair(a1,a1[metric]),pair(a0,a0[metric]))
        guard()
        pd.DataFrame(mats[b],index=weeks).to_csv(f'weekly{b}.csv',index_label='week',float_format='%.15g')
    for data,cols,name in [(stats,'b hedge c seg weight yes n days net no5 no10 both','weights'),(acc,'b hedge c seg rule trades net no5 no10 both dd','results'),(contr,'b hedge c yes days base alt overlay ret','parts'),(meta,'b i hedge c seg test n1 n0 active','meta')]:
        guard();pd.DataFrame(data,columns=cols.split()).to_csv(name+'.csv',index=False)
if __name__=='__main__':main()
