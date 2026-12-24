"""Offline M15.11–15, plan #2471. Run in scripts/m1515."""
import sys,json,csv
from pathlib import Path
from types import SimpleNamespace
from datetime import date,timedelta
import pandas as pd
import numpy as np
from paired15 import paired
from check1515.reference import signals
sys.path.insert(0,'../m1510')
from run10 import archive,walk,reprice,decode,prepare,account

def share(week):
    if len(week)!=7 or not all(week):
        return None
    a=np.asarray(week)
    if not np.isfinite(a).all() or (a[:,0]<=0).any() or (a[:,1]<0).any() or (a[:,1]>a[:,0]).any():
        raise ValueError('bad turnover')
    return float(a[:,1].sum()/a[:,0].sum())

def screen(o1,o7,o21,o29,prior,recent):
    down=o29<o1
    if prior is None or recent is None:
        return down,None,None
    fade=recent<prior
    return down,fade,fade and o7*5>=o1*6 and o29<o21

def features(root,source):
    universe=pd.read_csv('../m1510/calendar.csv')
    days={}
    for i in range(8):
        with (root/f'days{i}.csv').open() as f:
            for c,d,o,cl,v,*_ in csv.reader(f):
                if d=='missing':continue
                if d>='2026-12-01':raise ValueError(d)
                days[c,d]=float(o),float(v)
    flows={}
    for i in range(8):
        with (source/f'flow{i}.jsonl').open() as f:
            for c,d,v in map(json.loads,f):
                if (c,d) in flows or len(v)!=14:raise ValueError(c)
                flows[c,d]=v
    assert set(flows)==set(zip(universe.coin,universe.signal))
    rows=[]
    for r in universe.itertuples():
        c=r.coin
        begin=date.fromisoformat(r.bn_start)
        def at(i):
            return days[c,str(begin+timedelta(days=i))]
        assert (date.fromisoformat(r.signal)-begin).days==30
        opens=[at(i)[0] for i in (0,1,7,21,29)]
        v=flows[c,r.signal]
        for i,pair in enumerate(v,15):
            if pair and not np.isclose(pair[0],at(i)[1],rtol=1e-8):
                raise ValueError((c,i))
        a,b=share(v[:7]),share(v[7:])
        args=(*opens[1:],a,b)
        flags=screen(*args)
        if tuple(signals(*args))!=flags:raise ValueError(c)
        rows.append(dict(coin=c,day=r.signal,lag=r.ok_age-30,official=r.official,
                         **dict(zip(('o0','o1','o7','o21','o29'),opens)),
                         prior=a,recent=b,down=flags[0],fade=flags[1],combo=flags[2]))
    return pd.DataFrame(rows).set_index('coin')

def simulate(root,late,hour,okx,source):
    x=features(root,source)
    bn={r.coin:(r,a,f,s,h) for r,a,f,s,h in prepare(root,late,hour) if r.age==30}
    raw=archive(okx)
    book={}
    for c,v in raw.items():
        row,status=decode(SimpleNamespace(day=x.loc[c,'day'],coin=c),v)
        bid,_=walk(v)
        if status=='ok' and bid:
            row[0].volume=bn[c][0].volume
            row[0].age=int(x.loc[c,'lag']+30)
            book[c]=reprice(row,bid,v)
    x['book']=x.index.isin(book)
    x.to_csv('features.csv',float_format='%.12g')
    same=x.book&(x.lag==0)
    lag=x.lag.abs()
    groups={'same':same,'verified':same&(x.official==1),'other':x.book&~same,
            'external':x.lag.isna()}
    for lo,hi in [(1,1),(2,3),(4,7),(8,14),(15,99999)]:
        groups['gap'+str(lo)]=x.book&lag.between(lo,hi)
        if hi<=14:groups['within'+str(hi)]=x.book&(lag<=hi)
    stats=[]
    ledgers={}
    summarized=[]
    for group,mask in groups.items():
        data=bn if group=='external' else book
        rules={'base':mask}
        if group in ('same','verified','external'):
            rules.update(down=mask&x.down,other_path=mask&~x.down,
                         fade=mask&(x.fade==True),combo=mask&(x.combo==True))
        for rule,selected in rules.items():
            rows=sorted([data[c] for c in x.index[selected]],key=lambda y:(y[-1],-y[0].volume,y[0].coin))
            summary=dict(group=group,rule=rule,candidates=len(rows))
            for omit in (False,True):
                for bp,slip in [(7,0),(14,0),(14,50)]:
                    if not any(not omit or not r.day.startswith('2025') for r,*_ in rows):
                        continue
                    z,m=account(rows,'fixed',bp,slip,omit)
                    stats.append(dict(m,rule=rule,group=group))
                    if not omit and bp==7:
                        ledgers[group,rule]=z
                        early=z.day<'2025'
                        recent=z.day>='2026'
                        summary.update(n=len(z),net=m['net'],dd=m['dd'],ex5=m['ex5weeks'],
                            exbest=m['net']-max(0,z.net.max()),early=z.net[early].sum(),
                            y25=z.net[~early&~recent].sum(),y26=z.net[recent].sum())
                    if not omit and bp==14 and not slip:summary['double']=m['net']
                    if omit and bp==7:summary['ex2025']=m['net']
                    if omit and bp==14:summary['severe' if slip else 'stress']=m['ex5weeks']
            summarized.append(summary)
    for name in ('same','verified','external'):
        frames=[z.assign(rule=k) for (g,k),z in ledgers.items() if g==name]
        pd.concat(frames).to_csv(name+'.csv',index=False,float_format='%.8f')
    s=pd.DataFrame(summarized)
    print(s.round(2).to_string(index=False))
    s.to_csv('summary.csv',index=False,float_format='%.6f')
    pd.DataFrame(stats).to_csv('results.csv',index=False,float_format='%.6f')
    for key in ('n','net','dd','stress','severe'):
        ref=pd.read_csv('../m1510/summary.csv').query("group=='same' and model=='book'").iloc[0]
        np.testing.assert_allclose(s.iloc[0][key],ref[key],atol=1e-6,rtol=0)
    diffs=[]
    for g in ('same','verified','external'):
        base=ledgers[g,'base']
        child=ledgers[g,'down']
        diffs.append(dict(group=g,**paired(base,child)))
    print(diffs)
    pd.DataFrame(diffs).to_csv('paired.csv',index=False,float_format='%.8f')
    z=ledgers['same','base'].set_index('coin')
    a=x.loc[z.index]
    parts=pd.DataFrame({f'{j}_{k}':a[k]/a[j]-1 for j,k in [('o0','o1'),('o1','o7'),('o7','o21'),('o21','o29')]})
    parts.groupby(z.net>0).median().to_csv('paths.csv',float_format='%.6f')
if __name__=='__main__':
    simulate(*map(Path,sys.argv[1:]))
