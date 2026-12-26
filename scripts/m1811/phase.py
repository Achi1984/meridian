"""Frozen #2551. UTC datetimes without offsets. No live market adapter."""
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
import numpy as np
import pandas as pd

H=(1,4,12,24,72)
def guard():
    if datetime.now(ZoneInfo('Europe/Vienna')).year>=2027:raise SystemExit('closed')

def read(path,**kwargs):
    guard()
    return pd.read_csv(path,**kwargs)

def classify(n0,n1,n2,n,h):
    if not (0<n<=200 and all(0<=i<=n for i in [n0,n1,n2]) and h in H):raise ValueError()
    v=n0-n1
    a=v-(n1-n2)
    if 5*n0<=n and v<0:key='panic'
    elif 2*n1>=n and 2*n0<n:key='onset'
    elif 2*n0<n and v<0:key='decline'
    elif 2*n0<n and 2*n1<n:key='stabilize'
    elif 2*n0>=n and 2*n1<n:key='recovery'
    else:key='other'
    return (key,v/(n*h),a/(n*h*h),key=='recovery' and a>0,
            key in ('onset','decline') and a<0,key in ('panic','stabilize'))

def features(df):
    assert not df.duplicated(['day','h','c']).any()
    assert df.day.max()<='2026-11-24'
    key=['day','h']
    alt=df[df['rank']>0].copy()
    total=alt.groupby(key).size().rename('total')
    prices=['p0','p1','p2','p3']
    z=alt[(alt[prices]>0).all(axis=1)].copy()
    for i in range(3):z[f'n{i}']=(z[prices[i]]>z[prices[i+1]]).astype(int)
    g=z.groupby(key)
    out=pd.concat([total,g.size().rename('n'),g[['n0','n1','n2']].sum()],axis=1).fillna(0).astype(int)
    out['covered']=10*out.n>=9*out.total
    rows=[classify(r.n0,r.n1,r.n2,r.n,r.Index[1]) if r.covered else ('missing',np.nan,np.nan,True,True,False) for r in out.itertuples()]
    out[['stage','speed','accel','long','short','pause']]=pd.DataFrame(rows,index=out.index)
    out['B']=(out.n0/out.n).where(out.covered)
    both=alt[(alt.v0>0)&(alt.v1>0)].groupby(key)
    out['nv']=both.size().reindex(out.index,fill_value=0)
    vol=both[['v0','v1']].sum().where(out.nv>=.9*out.total)
    anchors=[]
    for symbol in ('BTCUSDT','ETHUSDT'):
        u=df[df.c==symbol].set_index(key)
        anchors.append(u)
        out[symbol[:3]]=u.p0/u.p1-u.p1/u.p2
    out['lead']=out.ETH-out.BTC
    out['volume']=vol.v0/vol.v1-1
    share=vol/(vol+anchors[0][['v0','v1']]+anchors[1][['v0','v1']])
    out['rotation']=share.v0-share.v1
    return out.reset_index()

def prepare():
    f=features(read('../h18/inputs.csv'))
    f.to_csv('market.csv',index=False)
    f[['day','h','total','n','n0','n1','n2','covered','stage','speed','accel','long','short','pause']].to_csv('decisions.csv',index=False,float_format='%.14g')
    print(f.groupby('h').agg(days=('covered','size'),covered=('covered','sum'),vol=('volume','count')))
    x=read('../v44/events18.csv',usecols=['id','day','c','block','band','gone','S','S2','L','L2'])
    y=x.merge(f,on='day',how='left')
    assert len(y)==5*15127 and not y.duplicated(['id','h']).any()
    for h,z in y.groupby('h'):
        assert z.id.nunique()==15127 and z[['long','short','pause']].notna().all().all()
        guard()
        dest=Path(str(h));dest.mkdir(exist_ok=True)
        for tag in ('meta','series'):
            if not (dest/tag).exists():(dest/tag).symlink_to(Path('../v44',tag).resolve())
        z[['id','long','short','pause']].astype(int).to_csv(dest/'flags',header=False,index=False,sep=' ')
    y.to_csv('panel.csv',index=False)

if __name__=='__main__':guard();prepare()
