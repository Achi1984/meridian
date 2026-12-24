"""Offline M13 registry, study #2362."""
from pathlib import Path
from statistics import NormalDist
import hashlib
import io
import math
import numpy as np
import pandas as pd
from independent import reference

ROOT = Path(__file__).resolve().parents[1]
CAL = pd.date_range('2021-11-29','2026-11-30',freq='W-MON')
EVENT = '5c1a8b49b70f71f014799a6bea9c7f65f285762ae90393dbec16f37b91a9500c'


def plan(n, effect):
    if n < 1 or not 0 < effect < math.inf:
        raise ValueError('invalid plan')
    q = NormalDist().inv_cdf
    z = 3 if n == 1 else max(3, np.average([q(1-1/n), q(1-1/n/math.e)],
                                           weights=[1-np.euler_gamma,np.euler_gamma]))
    k = max(z,q(1-.05/n))+q(.8)
    return z, math.ceil((k/effect)**2), k/math.sqrt(52)


def holm(p):
    p = np.asarray(p)
    if not ((p>=0)&(p<=1)).all():
        raise ValueError('invalid probability')
    order = p.argsort()
    return np.minimum(1,np.maximum.accumulate(p[order]*np.arange(len(p),0,-1)))[order.argsort()]


def test_matrix(x):
    n = len(x)
    rng = np.random.default_rng(1332)
    starts = rng.integers(n,size=(20000,math.ceil(n/4)))
    idx = ((starts[:,:,None]+np.arange(4))%n).reshape(len(starts),-1)[:,:n]
    counts = np.bincount((idx+n*np.arange(len(idx))[:,None]).ravel(),
                         minlength=len(idx)*n).reshape(len(idx),n)
    sim = counts@(x-x.mean(axis=0))
    sd = x.std(axis=0,ddof=1)
    t = np.divide(x.mean(axis=0)*np.sqrt(n),sd,out=np.zeros_like(sd),where=sd>0)
    p = (1+(sim>=x.sum(axis=0)-1e-10).sum(axis=0))/20001
    p[sd==0] = 1
    return t,p


def weekly(day, net):
    dates = pd.DatetimeIndex(day)
    weeks = dates-pd.to_timedelta(dates.weekday,unit='D')
    if dates.hasnans or not weeks.isin(CAL).all() or dates.max()>=pd.Timestamp('2026-12-01') or not np.isfinite(net).all():
        raise ValueError('date or net outside study')
    return pd.Series(np.asarray(net),index=weeks).groupby(level=0).sum().reindex(CAL,fill_value=0).to_numpy()


def build(root=ROOT):
    rows, aliases, vectors = [], [], []
    def add(key, family, issue, source, r, day, net, total=None, legs=1):
        v = weekly(day,net)
        if len(net)!=r.n*legs or abs(v.sum()-(r.net if total is None else total))>1e-4:
            raise ValueError((key,len(net),r.n,v.sum(),r.net))
        info = dict(id=key,family=family,issue=issue,source=source,n=r.n,legs=legs,net=v.sum())
        for old, prior in zip(rows,vectors):
            if old['family']==family and old['n']==r.n and np.allclose(v,prior,rtol=0,atol=1e-6):
                aliases.append(dict(**info,original=old['id']))
                return
        rows.append(info)
        vectors.append(v)
    def read(path):
        return pd.read_csv(root/path)
    trades = pd.read_csv(io.BytesIO(b''.join((root/f'risk/trades.part{i:02}').read_bytes() for i in range(7))))
    for group,source,issue in [('risk','risk/results.csv',2346),('selection','selection/accounts.csv',2349),
                               ('regime','regime/accounts.csv',2352),('neighbors','neighbors/trials.csv',2355),
                               ('validation','validation/results.csv',2359)]:
        for r in read(source).query("block=='full' and bp==10").itertuples():
            if group=='risk':
                key = f'{r.rule}-{r.depth_weight}'
                d = trades.query("block=='full' and bp==10 and rule==@r.rule and depth_weight==@r.depth_weight")
            elif group=='selection':
                key = r.mode
                d = read('selection/entries.csv').query('mode==@key')
            elif group=='validation':
                key = r.series
                d = read('validation/full10.csv' if key in ['joint','cap'] else f'regime/ledger_{key}.csv')
                if key=='cap':
                    d.net *= np.minimum(1,2.50/d.planned)
            else:
                key = r.mode if group=='regime' else r.name
                d = read(f'{group}/ledger_{key}.csv')
            add(group+'-'+key,'account',issue,source,r,d.day,d.net)
    def check(file,digest):
        if hashlib.sha256((root/file).read_bytes()).hexdigest()!=digest:
            raise ValueError(file)
    check('events2329.csv',EVENT)
    e = read('events2329.csv')
    e.day = pd.to_datetime(e.day)
    for r in read('selection/phases.csv').itertuples():
        d = e[e.age==r.age].dropna(subset=[r.side])
        if r.phase!='all':
            d = d[d.phase==r.phase]
        add(f'{r.age}-{r.phase}-{r.side}','event',2349,'selection/phases.csv',r,d.day,d[r.side])
    for line in (root/'risk/files.sha256').read_text().splitlines()[:8]:
        digest,file = line.split()
        check(file,digest)
    days = pd.concat([pd.read_csv(root/f'days{i}.csv',header=None) for i in range(8)])
    opens = days[(days[1]<'2026-12-01')&(days[4]>0)].set_index([0,1],verify_integrity=True)[2].astype(float).to_dict()
    a,b = [e[e.age==age].dropna(subset=['long','short','paid','cost']).set_index('coin',verify_integrity=True) for age in [60,90]]
    hist = [[opens[c,str((day-pd.Timedelta(days=i)).date())] for i in range(31,0,-1)] for c,day in a.day.items()]
    flags = dict(long=True,short=False,momentum30=[v[-1]>v[0] for v in hist],
                 sma10_30=[3*sum(v[-10:])>sum(v[-30:]) for v in hist])
    for r in read('selection/trend.csv').itertuples():
        add('trend-'+r.model,'event',2349,'selection/trend.csv',r,a.day,np.where(flags[r.model],a.long,a.short))
    common = a.index.intersection(b.index)
    a,b = a.loc[common],b.loc[common]
    for r in read('regime/switch_legs.csv').query("group not in ['early','late']").itertuples():
        d = a if r.age==60 else b
        if r.sample=='available':
            d = e[e.age==r.age].dropna(subset=['long','short','paid','cost'])
        if r.group!='full':
            d = d[d.phase==r.group]
        add(f'{r.sample}-{r.age}-{r.group}-{r.side}','event',2352,'regime/switch_legs.csv',r,d.day,d[r.side])
    for r in read('regime/switch_pairs.csv').query("group not in ['early','late']").itertuples():
        x = a if r.group=='full' else a[a.phase==r.group]
        y = b.loc[x.index]
        for side in ['long','short']:
            add(f'pair-{r.group}-{side}','pair',2352,'regime/switch_pairs.csv',r,
                pd.concat([x.day,y.day]),pd.concat([x.short,y[side]]),r.net if side=='long' else r.twice_short,2)
    df = pd.DataFrame(rows)
    df['t'],df['p'] = test_matrix(np.column_stack(vectors))
    df['holm'] = holm(df.p.values)
    np.testing.assert_allclose(df.holm,reference.holm(df.p.values))
    n = len(df)
    df['threshold'] = plan(n,.1)[0]
    df['candidate'] = (df.t>df.threshold)&(df.holm<=.05)
    powers = []
    for effect in [.05,.1,.2,.3,.5]:
        z,w,mde = plan(n,effect)
        if w!=reference.weeks(n,effect) or z!=reference.threshold(n):
            raise ValueError('reference mismatch')
        powers.append(dict(n=n,effect_sd=effect,weeks=w,mde_52_sd=mde))
    for name,data in [('registry',df),('repeats',pd.DataFrame(aliases)),('power',pd.DataFrame(powers))]:
        data.to_csv(name+'.csv',index=False,float_format='%.9f')
    print(df.groupby('family').size(),len(aliases),df.candidate.sum())
    print(df.sort_values('p').groupby('family').head(2).to_string(index=False))


if __name__=='__main__':
    build()
