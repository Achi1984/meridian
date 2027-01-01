"""Fixed entry windows. Compare budget overlays on identical signals."""
from pathlib import Path
import sys
import pandas as pd
sys.path[:0]=[str(Path('../'+x).resolve()) for x in ('qt621-640','qt481-500')]
from compare640 import data,select
from portfolio500 import cluster,weight

def cap(rho,used,count):
    if not (-1<=rho<=1 and 0<=used<=.5 and count in (1,2)):
        raise ValueError('cap')
    return min(.5,(1/(1+max(0,rho))-used)/count)

def allocate(d,rho,ref=None):
    busy={}
    for t,b in pd.DataFrame(cluster(d)).groupby('start'):
        busy={s:v for s,v in busy.items() if v[0]>t}
        used=sum(x[1] for x in busy.values())
        r=float(rho.at[t])
        w=cap(r,used,len(b))
        if ref and abs(ref(r,used,len(b))-w)>1e-12:
            raise ValueError('cap reference')
        if used+len(b)*w>1/(1+max(0,r))+1e-12:
            raise ValueError('budget')
        kind='same' if len(b)==2 else 'later' if busy else 'solo'
        for x in b.itertuples():
            busy[x.symbol]=(x.end,w)
            yield dict(start=t,end=x.end,group=x.group,symbol=x.symbol,kind=kind,
                filled=x.filled,used=used,allocation=w,raw=x.pnl/2000,limited=w*x.pnl/1000)

def simulate(e):
    groups=e.groupby('group').agg(start=('start','min'),end=('end','max'),fills=('filled','sum'),
                                  raw=('raw','sum'),limited=('limited','sum'))
    hist=[]
    nav={k:1000. for k in ['kelly','shadow','refit','fix','fixcap']}
    peak=nav.copy()
    dd=dict.fromkeys(nav,0.)
    active=[0,0]
    for r in groups.itertuples():
        w=weight([x for t,x,y in hist if t<r.start])
        v=weight([y for t,x,y in hist if t<r.start])
        if r.fills:
            hist.append((r.end,r.raw,r.limited))
            active[0]+=int(w>0)
            active[1]+=int(v>0)
        for k,x in zip(nav,[w*r.raw,w*r.limited,v*r.limited,.25*r.raw,.25*r.limited]):
            nav[k]+=min(1000,nav[k])*x
            peak[k]=max(peak[k],nav[k])
            dd[k]=max(dd[k],100*(1-nav[k]/peak[k]))
    return dict(active=active[0],refit_active=active[1],**{k:x-1000 for k,x in nav.items()},
                **{k+'_dd':x for k,x in dd.items()})

def run(ref=None):
    a=data()
    rho=pd.read_csv('../btc261-270/rho.csv',parse_dates=['start']).set_index('start').rho
    base=a[a.symbol.isin(['ALGO','DOT'])]
    shared=base[(base.cost==1)&(base.share>0)].groupby('start').base.agg(['sum','size'])
    worst=shared[shared['size']==2]['sum'].idxmin()
    out=[]
    detail=[]
    for cost,b in base.groupby('cost'):
        for arm in ('base','dot'):
            g=select(b,arm)
            days=g.groupby(g.start.dt.date).base.sum().nlargest(3).index
            for case,z in [('all',g),('omit_joint',g[g.start!=worst]),('omit_days',g[~g.start.dt.date.isin(days)])]:
                e=pd.DataFrame(allocate(z,rho,ref))
                out.append(dict(cost=cost,arm=arm,case=case,**simulate(e)))
                if case=='all':
                    for kind,x in e.groupby('kind'):
                        detail.append(dict(cost=cost,arm=arm,kind=kind,starts=x.start.nunique(),fills=x.filled.sum(),
                            raw=x.raw.sum()*1000,limited=x.limited.sum()*1000,
                            worst=x.groupby('start').raw.sum().min()*1000,worst_cap=x.groupby('start').limited.sum().min()*1000))
    weak=[]
    for (s,k),g in a.groupby(['symbol','cost']):
        x=g[g.residual<0]
        daily=x.groupby(x.start.dt.date).base.sum()
        weak.append(dict(symbol=s,cost=k,n=len(x),fills=x.share.gt(0).sum(),net=x.base.sum(),
                         ex3=x.base.sum()-daily.clip(lower=0).nlargest(3).sum()))
    if not ref:
        for name,rows in [('risk',out),('overlap',detail),('weak',weak)]:
            pd.DataFrame(rows).to_csv(name+'.csv',index=False,float_format='%.10g')

if __name__=='__main__':
    run()
