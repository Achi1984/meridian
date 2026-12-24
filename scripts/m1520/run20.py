"""M15.16–20 offline attribution #2474. Run from scripts/m1520."""
import sys,zipfile,csv,io
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import pandas as pd
sys.path.insert(0,'../m1510')
from run10 import archive,decode,walk,reprice
from bootstrap import compare
from check1520.reference import threshold

START=pd.Timestamp('2021-12-01')
END=pd.Timestamp('2026-12-01')

def market(folder,c):
    out={}
    for path in folder.glob(c+'USDT-15m-*.zip'):
        if not '2023-01'<=path.stem[-7:]<='2026-11':continue
        with zipfile.ZipFile(path) as z, z.open(z.namelist()[0]) as src:
            for a in csv.reader(io.TextIOWrapper(src)):
                if a[0].isdigit() and int(a[0])%3600000==0:
                    out[int(a[0])//3600000]=float(a[1])
    return out

def load(root,raw,btc1,btc2,eth):
    f=pd.read_csv('../m1515/features.csv').query('lag==0 and book').set_index('coin')
    panel=pd.concat([pd.read_csv(p,float_precision='round_trip') for p in Path('../m1485').glob('panel????.csv')])
    panel=panel.query("age==30 and status=='ok'").set_index('coin')
    prices={}
    for i in range(8):
        with (root/f'days{i}.csv').open() as fp:
            for c,d,o,*_ in csv.reader(fp):
                if d=='missing':continue
                if d>='2026-12-01':raise ValueError(d)
                if c in f.index or c in ('BTCUSDT','ETHUSDT'):prices[c,d]=float(o)
    markets=[market(btc1,'BTC')|market(btc2,'BTC'),market(eth,'ETH')]
    data=archive(raw)
    records=[]
    for c,r in f.iterrows():
        day=pd.Timestamp(r.day)
        assert START<=day and day+pd.Timedelta(days=5)<END
        def price(j,s=c):
            return prices[s,str((day-pd.Timedelta(days=30-j)).date())]
        ret=lambda s:price(29,s)/price(1,s)-1
        coin,btc,ethret=map(ret,[c,'BTCUSDT','ETHUSDT'])
        p=panel.loc[c]
        assert p.day==r.day and bool(r.down)==(coin<0)
        x=data[c]
        row,status=decode(SimpleNamespace(day=r.day,coin=c),x)
        bid,reason=walk(x)
        assert status==reason=='ok'
        b=reprice(row,bid,x)
        time=int(day.timestamp())//3600
        bench=np.mean([[m[time+h]/m[time]-1 for h in range(121)] for m in markets],axis=0)
        records.append(dict(coin=c,day=r.day,volume=p.volume,depth=p.depth,oi=p.oi,funding=p.funding,
            buyer_change=r.recent-r.prior,move=coin,late=price(29)/price(21)-1,btc=btc,eth=ethret,
            momentum=int(p.momentum),breakout=int(p.breakout),opened=row,book=b,bench=bench))
    assert len(records)==65
    return sorted(records,key=lambda a:(a['day'],-a['volume'],a['coin']))

def side(r,rule):
    if rule in ('momentum','breakout'):return r[rule]
    if rule=='all':return -1
    if r['move']>=0:return 0
    if rule in ('btc','both') and r['move']>=r['btc']:return 0
    if rule in ('eth','both') and r['move']>=r['eth']:return 0
    return -1

def leg(row,s,bp,slip):
    r,a,f,_,_=row
    fee=bp/10000
    credit=-s*f
    # Account for the notional of both the entry and the eventual close.
    level=(.90+fee-credit[:-1])/(1-fee) if s==1 else (1.10-fee+credit[:-1])/(1+fee)
    level=r.entry*(np.maximum(.90,level) if s==1 else np.clip(level,0,1.10))
    hits=np.flatnonzero(a[:,2]<=level if s==1 else a[:,1]>=level)
    t=int(hits[0]) if len(hits) else 120
    px=r.exit
    if t<120:
        check=threshold(float(r.entry),s,float(credit[t]),bp)
        if not np.isclose(check,level[t],rtol=1e-10,atol=1e-12):raise ValueError('threshold')
        px=(min(a[t,0],level[t]) if s==1 else max(a[t,0],level[t]))*(1-s*slip/10000)
    marks=np.r_[a[:min(t+1,120),0],px]/r.entry
    curve=250*(s*(marks-1)+credit[np.minimum(np.arange(len(marks)),t)]-fee)
    curve[-1]-=250*fee*marks[-1]
    result=dict(hour=t,price=250*s*(px/r.entry-1),credit=250*credit[t],fees=250*fee*(1+px/r.entry),net=curve[-1])
    return curve,result

def simulate(rows,mode,rule,bp=7,slip=0,omit=False):
    curve=np.zeros((END-START).days*24+1)
    occupied=[]
    trades=[]
    for r in rows:
        s=side(r,rule)
        if not s or (omit and r['day'].startswith('2025')):continue
        h=(pd.Timestamp(r['day'])-START).days*24
        occupied=[t for t in occupied if t>h]
        if len(occupied)>=4 or 5000+curve[:h+1].sum()<(len(occupied)+1)*250+250*bp/10000:continue
        pnl,m=leg(r[mode],s,bp,slip)
        occupied.append(h+len(pnl)-1)
        curve[h:h+len(pnl)]+=np.diff(pnl,prepend=0.)
        market_pnl=250*s*r['bench'][m['hour']]
        trades.append(dict(coin=r['coin'],day=r['day'],side=s,**m,market=market_pnl,residual=m['price']-market_pnl))
    z=pd.DataFrame(trades)
    eq=np.r_[5000.,5000+curve.cumsum()]
    np.testing.assert_allclose(z.net.sum(),eq[-1]-5000,atol=1e-7)
    z['week']=pd.to_datetime(z.day).dt.to_period('W-SUN').dt.start_time.dt.strftime('%Y-%m-%d')
    w=z.groupby('week').net.sum()
    pos=w[w>0]
    best=pos.nlargest(5).sum()
    return z,dict(mode=mode,rule=rule,bp=bp,slip=slip,omit=omit,n=len(z),net=z.net.sum(),
                  dd=100*(1-eq/np.maximum.accumulate(eq)).max(),top5=best,
                  share=100*best/pos.sum() if len(pos) else np.nan,ex5=z.net.sum()-best)

def save(z,name):
    z.to_csv(name+'.csv',index=False,float_format='%.8f')

def run(rows):
    ledgers={}
    stats=[]
    for mode,rules in [('book',['all','down','btc','eth','both']),('opened',['down','momentum','breakout'])]:
        for rule in rules:
            for omit in (False,True):
                for bp,slip in [(7,0),(14,0),(14,50)]:
                    z,m=simulate(rows,mode,rule,bp,slip,omit)
                    stats.append(m)
                    if bp==7 and not omit:
                        ledgers[mode,rule]=z
    tab=pd.DataFrame(stats)
    save(tab,'results')
    save(pd.concat([z.assign(mode=k,rule=r) for (k,r),z in ledgers.items()]),'trades')
    base=ledgers['book','down']
    old=pd.read_csv('../m1515/same.csv').query("rule=='down'").set_index('coin')
    np.testing.assert_allclose(old.loc[base.coin].net,base.net,atol=1e-7,rtol=0)
    weeks=base.groupby('week').agg(n=('coin','size'),coins=('coin',lambda s:' '.join(s)),
        **{k:(k,'sum') for k in ['price','market','residual','credit','fees','net']}).sort_values('net',ascending=False).reset_index()
    weeks['group']=np.select([weeks.index<5,weeks.net<0],['best5','loss'],'rest')
    save(weeks,'weeks')
    print(weeks.groupby('group').sum(numeric_only=True).round(2))
    features=pd.DataFrame([{k:v for k,v in r.items() if k not in ('book','opened','bench')} for r in rows])
    save(features,'features')
    a=base.merge(features,on=['coin','day'],validate='one_to_one')
    a['group']=np.select([a.net>=50,a.net<0],['big','loss'],'rest')
    cols=['move','late','buyer_change','volume','depth','oi','funding','btc','eth']
    g=a.groupby('group')
    profiles=g[cols].median().join(g[cols].count().add_suffix('_n')).join(g.size().rename('n')).reset_index()
    save(profiles,'profiles')
    print(profiles.to_string(index=False))
    comparisons=[]
    for mode,r in [('book','both'),('opened','momentum'),('opened','breakout')]:
        comparisons.append(dict(mode=mode,candidate=r,**compare(ledgers[mode,'down'],ledgers[mode,r])))
    save(pd.DataFrame(comparisons),'comparisons')
    save(pd.concat([z.assign(rule=r) for (m,r),z in ledgers.items() if m=='opened']).groupby(['rule','side']).net.agg(['size','sum']).reset_index(),'sides')
    print(tab[(~tab.omit)&(tab.bp==7)|(tab.omit)&(tab.slip==50)].round(2).to_string(index=False))

if __name__=='__main__':run(load(*map(Path,sys.argv[1:])))
