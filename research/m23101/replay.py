"""Frozen #3020. All positions are long, PnL in USDT on 100 initial notional."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
import account91 as prev
import risk51 as risk
from risk51 import Q,DAY
from phase import phases


def split(n):
    path=n.copy()
    path[98:]=n[97]+(.5 if n[96]>0 else 0)*(n[98:]-n[97])
    return path


def contest(old,new,k,end,bp,weight):
    """Incremental hold vs liquidating at k+1, reinvesting until conflict+24h."""
    n,p,v=old
    b,y,w=new
    j=min(k+96,end)
    if min(v[k+1],v[j],w[1],w[96])<=0:
        raise ValueError('conflict gap')
    # Difference of net marks cancels opening fees, subtract both sides at reset.
    fresh=(b[96]-b[1])*y[0]/y[1]-200*bp/10000
    keep=weight*(n[j]-n[k+1])
    return keep,fresh,100/ p[0]*p[k+1]*weight*fresh/100


def algo_paths(root,algo,bp):
    paths={}
    for x in algo.itertuples():
        missing=set()
        p,r=risk.path(root,x.era,'ALGO',x.entry,x.exit)
        vals={t:z for t,z,_,_ in risk.mark(p,r,x.entry,x.exit,100,bp,missing)}
        if abs(vals[x.exit]-x.base)>1e-6:
            raise ValueError('ALGO')
        paths[x.entry]=(vals,missing)
    return paths


def equity(positions,ap):
    # Sparse changes in cumulative marked PnL. Off-grid ALGO exits settle by next grid.
    changes={}
    holes=set()
    for x in positions:
        if x.symbol=='ALGO':
            vals,gap=ap[x.entry]
            holes.update(gap)
            points=sorted(vals.items())
        else:
            points=[]
            for i,z in enumerate(x.path):
                t=x.entry+i*Q
                if x.volume[i]==0:
                    holes.add(t)
                else:
                    points.append((t,z))
        last=0.
        for t,z in points:
            tick=((t+Q-1)//Q)*Q
            changes[tick]=changes.get(tick,0.)+z-last
            last=z
        if abs(last-x.net)>1e-6:
            raise ValueError('end mark')
    stamps=sorted(changes)
    curve=1000+np.cumsum([changes[t] for t in stamps])
    return np.r_[1000.,curve[[t not in holes for t in stamps]]],len(holes)


def run(root,out,claude=None,copilot=None):
    df=pd.read_csv(out/'events.csv')
    tracks=np.load(out/'tracks.npy')
    algo=pd.read_csv(out/'algo_rows.csv')
    labels=phases(root,df)
    if len(df)!=1342 or tracks.shape!=(1342,3,289):
        raise ValueError('population')
    for n,_,_ in tracks:
        if claude:
            np.testing.assert_allclose(split(n),claude(n.tolist()),atol=1e-10,rtol=0)
    results,groups,conflicts=[],[],[]
    for (market,bp),g in df.groupby(['market','bp'],sort=False):
        era='early' if market=='early' else 'OKX'
        a,z=risk.WINDOWS[era]
        ag=algo[(algo.era==era)&(algo.bp==bp)]
        ap=algo_paths(root,ag,bp)
        grid=pd.period_range(pd.Timestamp(a,unit='ms'),pd.Timestamp(z-1,unit='ms'),freq='W-SUN')
        def weeks(pairs):
            t,v=zip(*pairs)
            u=pd.to_datetime(t,unit='ms').to_period('W-SUN')
            return pd.Series(v,index=u).groupby(level=0).sum().reindex(grid,fill_value=0.)
        for slots in [1,3]:
            for model in ['base','delay','win72','half']:
                key=dict(market=market,bp=bp,slots=slots,model=model)
                rows=[]
                for x in g.itertuples():
                    n,_,v=tracks[x.Index]
                    end={'base':96,'delay':97,'win72':x.win72_step,'half':x.win72_step}[model]
                    path=(split(n) if model=='half' else n)[:end+1]
                    rows.append((x.entry,x.entry+end*Q,x.symbol,path[-1],x.entry+DAY,x.Index,path,v))
                if slots==3:
                    rows.extend((x.entry,x.exit,'ALGO',x.base,x.exit,-1,None,None) for x in ag.itertuples())
                rows.sort(key=lambda x:(x[0],x[2]=='ALGO',x[2]))
                if any(not a<=r[0]<r[1]<z for r in rows):
                    raise ValueError('scope')
                taken,reasons=prev.choose([x[:4] for x in rows],slots)
                if 'cash' in reasons:
                    raise ValueError('capital')
                f=pd.DataFrame(rows,columns='entry exit symbol net anchor ix path volume'.split())
                f['pnl']=f.net.where(np.array(reasons)=='',0.)
                if model=='base':
                    baseline=f
                if not f[['entry','symbol']].equals(baseline[['entry','symbol']]):
                    raise ValueError('different population')
                if model=='win72':
                    full_indices=taken
                if model=='half' and taken!=full_indices:
                    raise ValueError('partial sale freed a slot')
                deals=f.iloc[taken].copy()
                if slots==1 and model in ('win72','half'):
                    for i,x in enumerate(f.itertuples()):
                        if not reasons[i]:
                            old=x
                            continue
                        k=(x.entry-old.entry)//Q
                        end=(old.exit-old.entry)//Q
                        if k not in (96,192) or end<=k:
                            raise ValueError('conflict clock')
                        weight=.5 if model=='half' and end==288 else 1.
                        keep,fresh,equal=contest(tracks[old.ix],tracks[x.ix],k,end,bp,weight)
                        conflicts.append(dict(**key,entry=x.entry,incumbent=old.symbol,challenger=x.symbol,
                            kind='delay' if end==97 else 'extension',same=x.symbol==old.symbol,
                            keep=keep,new100=fresh,new_equal=equal))
                payouts=[]
                for x in deals.itertuples():
                    first=0.
                    if model=='half' and x.symbol!='ALGO' and x.exit==x.entry+3*DAY:
                        first=x.path[97]/2
                        payouts.append((x.entry+97*Q,first))
                    payouts.append((x.exit,x.net-first))
                curve,holes=equity(list(deals.itertuples()),ap)
                dd=prev.drawdown(curve)
                if copilot and abs(dd-copilot(curve.tolist()))>1e-7:
                    raise ValueError('drawdown mismatch')
                if abs(curve[-1]-1000-deals.net.sum())>1e-6:
                    raise ValueError('equity')
                lo,hi=prev.band(weeks(list(zip(f.anchor,f.pnl-baseline.pnl))))
                net=deals.net.sum()
                ex5=prev.stress(deals.net)
                exw=prev.stress(weeks(payouts))
                results.append(dict(**key,filled=len(deals),net=net,delta=net-baseline.pnl.sum(),
                    dd15=dd,holes=holes,ex5=ex5,ex5weeks=exw,low=lo,high=hi,
                    passed=lo>0 and min(net,ex5,exw)>0))
                deals['year']=pd.to_datetime(deals.entry,unit='ms').dt.year
                deals['phase']=[labels[t] if s!='ALGO' else 'ALGO' for t,s in zip(deals.entry,deals.symbol)]
                for (year,phase),h in deals.groupby(['year','phase']):
                    groups.append(dict(**key,year=year,phase=phase,n=len(h),net=h.net.sum()))
    summary=pd.DataFrame(results)
    prior=pd.read_csv(Path(__file__).resolve().parents[1]/'m2351/accounts.csv')
    check=summary.merge(prior,on=['market','bp','slots','model'],validate='1:1')
    if len(check)!=32 or not np.allclose(check.net_x,check.net_y,rtol=0,atol=1e-6):
        raise ValueError('previous results')
    c=pd.DataFrame(conflicts)
    c['edge']=c.keep-c.new_equal
    c['wins']=c.edge>0
    identical=c[c.same & (c.kind=='extension')]
    if (identical.edge<=0).any():
        raise ValueError('same-asset round trip')
    if not np.allclose(check.query('slots==1').dd15_x,check.query('slots==1').dd15_y,atol=1e-6,rtol=0):
        raise ValueError('single account risk mismatch')
    table=c.groupby(['market','bp','model','kind','same']).agg(
        n=('edge','size'),wins=('wins','sum'),mean_hold=('keep','mean'),mean_new=('new100','mean'),
        mean_equal=('new_equal','mean'),mean_edge=('edge','mean'),median_edge=('edge','median')).reset_index()
    for name,data in [('accounts',summary),('groups',pd.DataFrame(groups)),('contests',table),('detail',c)]:
        data.to_csv(out/(name+'.csv'),index=False,float_format='%.8f')
    print(len(check),'baselines checked,',len(c),'paired comparisons,',len(summary),'accounts')


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
