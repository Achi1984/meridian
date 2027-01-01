from inputs560 import keys,collect,pd,sys,Path
import zipfile
from decimal import Decimal as D, ROUND_FLOOR
sys.path[:0]=[str(Path('../'+x).resolve()) for x in ('qt461-480','qt481-500','qt521-540')]
from evidence import sales
from route540 import route
from portfolio500 import cluster,weight

def tape(path):
    with zipfile.ZipFile(path) as z:
        with z.open(z.namelist()[0]) as f:
            header=None if f.read(1).isdigit() else 0
    a=pd.read_csv(path,header=header,usecols=[0,1,2,5,6],dtype={1:str,2:str})
    a.columns=['id','px','qty','ms','sell']
    a.ms=a.ms.astype('int64')
    if a.sell.dtype!='bool': raise ValueError(path)
    if not a.ms.is_monotonic_increasing or a.id.duplicated().any() or a.sell.isna().any():
        raise ValueError(path)
    return a.set_index('ms',drop=False)

def prepare():
    d=pd.read_csv('../btc211-220/new.csv')
    files=collect(keys(d))
    d.start=pd.to_datetime(d.start)
    out=[]
    diffs=[]
    for (s,day),a in d.groupby(['symbol',d.start.dt.date]):
        z=tape(files[f'{s}USDT-aggTrades-{day}.zip'])
        tick=D('.001' if s=='DOT' else '.00001')
        for t,g in a.groupby('start'):
            ms=t.value//10**6
            u=z.loc[ms:ms+59999]
            if u.empty:
                raise ValueError(('opening',s,t))
            if D(u.px.iloc[0])!=D(str(g.opening.iloc[0])):
                diffs.append(dict(symbol=s,start=t,opening=g.opening.iloc[0],first=u.px.iloc[0]))
            lim=(D(str(g.opening.iloc[0]))*D('.9998')).quantize(tick,rounding=ROUND_FLOOR)
            usd=float(sales(u[['ms','px','qty','sell']].itertuples(index=False,name=None),ms,str(lim)))
            if usd and not g.limit.eq(float(lim)).all():
                raise ValueError(('cross',s,t))
            part=min(1.,usd/1000)
            for r in g.itertuples():
                out.append(dict(symbol=s,start=t,cost=r.cost,vol=r.vol_ratio,part=part,
                    partial=part*r.maker,direct=r.taker,adaptive=route(r.vol_ratio,usd,r.maker,r.taker)))
    pd.DataFrame(diffs,columns=['symbol','start','opening','first']).to_csv('mismatch.csv',index=False)
    fresh=pd.DataFrame(out)
    old=pd.read_csv('../qt521-540/routes.csv',parse_dates=['start'])
    a=pd.concat([fresh,old[old.symbol!='XRP'][fresh.columns]])
    phase=pd.read_csv('../btc211-220/phase.csv',parse_dates=['start'])
    if a.duplicated(['symbol','start','cost']).any():
        raise ValueError('duplicate')
    a=a.merge(phase[['symbol','start','warm']],how='outer',on=['symbol','start'],validate='many_to_one')
    if a.isna().any().any() or len(a)!=2*len(phase):
        raise ValueError('coverage')
    a.sort_values(['start','symbol','cost']).to_csv('full.csv',index=False,float_format='%.12g')

def account(g,n,ref=None):
    h=[]
    nav=fixed=peak=1000.
    dd=active=overlap=fills=0
    for _,x in pd.DataFrame(cluster(g)).groupby('group') if len(g) else []:
        prior=[v for end,v in h if end<x.start.min()]
        w=weight(prior)
        if ref and abs(ref(prior)-w)>1e-8:
            raise ValueError('weight')
        r=x.pnl.sum()/(1000*n)
        overlap+=int(x.reserved.max()>1)
        fills+=x.filled.sum()
        if x.filled.sum():
            h.append((x.end.max(),r))
            active+=int(w>0)
        nav+=min(nav,1000)*w*r
        fixed+=min(fixed,1000)*.25*r
        peak=max(peak,nav)
        dd=max(dd,1-nav/peak)
    return dict(signals=len(g),fills=fills,overlap=overlap,groups=len(h),active=active,kelly=nav-1000,
                fixed=fixed-1000,dd_pct=100*dd)

def study(ref=None):
    a=pd.read_csv('full.csv',parse_dates=['start'])
    a['maker']=a.adaptive
    a['limit']=1.
    a.loc[(a.vol<5)&(a.part==0),'limit']=float('nan')
    results=[]
    for k,b in a.groupby('cost'):
        for year in ['all','23plus',*range(2022,2027)]:
            d=b if year=='all' else b[b.start.dt.year>=2023] if year=='23plus' else b[b.start.dt.year==year]
            for arm,x in [('base',d),('warm',d[d.warm])]:
                for s in ['ALGO','DOT','mix']:
                    z=x if s=='mix' else x[x.symbol==s]
                    results.append(dict(year=year,cost=k,arm=arm,symbol=s,**account(z,2 if s=='mix' else 1,ref)))
    if ref:
        return
    pd.DataFrame(results).to_csv('accounts.csv',index=False,float_format='%.10g')
    for file,cols in [('years',[]),('details',['warm','fast'])]:
        a['fast']=a.vol>=5
        a.groupby(['symbol',a.start.dt.year.rename('year'),'cost']+cols).agg(
            signals=('start','size'),fills=('limit','count'),direct=('direct','sum'),
            partial=('partial','sum'),adaptive=('adaptive','sum'),wins=('adaptive',lambda x:x.clip(lower=0).sum()),
            losses=('adaptive',lambda x:x.clip(upper=0).sum()),ex3=('adaptive',lambda x:x.sum()-x.clip(lower=0).nlargest(3).sum())
        ).to_csv(file+'.csv',float_format='%.10g')

if __name__=='__main__':
    prepare()
    study()
