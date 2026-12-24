"""M15.46/49/50. Offline event filters and comparative OKX audit #2492."""
from pathlib import Path
import sys
from unittest.mock import patch
import pandas as pd
import numpy as np
sys.path.insert(0,'../m1540')
import run40

FILTERS=('oi','phase','both')
FIELDS=['move','oi24','funding','volume','depth','sigma']


def choose(rule,oi,phase):
    rising=pd.notna(oi) and np.isfinite(oi) and oi>0
    allowed=phase in ('flat','down')
    return {'oi':rising,'phase':allowed,'both':rising and allowed}[rule]


def features(rows):
    x=pd.DataFrame([{k:r[k] for k in ('coin','day','volume','oi24')} for r in rows])
    p=pd.concat([pd.read_csv(f) for f in Path('../m1485').glob('panel????.csv')])
    for y in (p.query("age==30 and status=='ok'")[['coin','day','phase','depth','funding']],
              pd.read_csv('../m1545/size_features.csv')[['coin','day','sigma']],
              pd.read_csv('../m1515/features.csv')[['coin','day','o1','o29']]):
        x=x.merge(y,on=['coin','day'],validate='one_to_one')
    x['move']=x.o29/x.o1-1
    assert len(x)==112 and (x['move']<0).all() and (x.day<'2026-11-26').all()
    for k in FILTERS:x[k+'_keep']=[choose(k,o,b) for o,b in zip(x.oi24,x.phase)]
    return x


def attribution(x,k,period):
    rejected=x[~x[k+'_keep']]
    losses=rejected.net[rejected.net<0]
    gains=rejected.net[rejected.net>0]
    return dict(rule=k,period=period,n=len(x),skipped=len(rejected),avoided_n=len(losses),
                avoided=-losses.sum(),forgone_n=len(gains),forgone=gains.sum(),
                delta=-rejected.net.sum(),reference=x.net.sum(),net=x.net.sum()-rejected.net.sum())


def run(rows):
    # Reuse M15.40's bucket check without exporting its unrelated gap table.
    with patch.object(run40,'save',return_value=None):
        run40.prepare(rows)
    x=features(rows)
    logs={}
    runs=[]
    for rule in ('conditional','hold','always','binance',*FILTERS):
        selected=rows
        if rule in FILTERS:
            ids=set(x.loc[x[rule+'_keep'],'coin'])
            selected=[r for r in rows if r['coin'] in ids]
        for omit in (0,2025):
            for bp,slip in [(7,0),(14,0),(14,50)]:
                ledger,m=run40.simulate(selected,'conditional' if rule in FILTERS else rule,bp,slip,omit)
                if m['blocked']:raise ValueError('Attribution requires no blocked replacements')
                runs.append(dict(m,rule=rule))
                if not omit and bp==7:logs[rule]=ledger
    ref=logs['conditional']
    x=x.merge(ref[['coin','day','net','reason']],on=['coin','day'],validate='one_to_one')
    assert len(x)==112
    x['result']=np.select([x.net<0,x.net>0],['loss','gain'],'flat')
    g=x.groupby('result')
    run40.save(x,'okx_features')
    run40.save(g[FIELDS].median().join(g[FIELDS].count().add_suffix('_n')).join(g.size().rename('n')).reset_index(),'okx_profiles')
    cuts=[]
    for rule in FILTERS:
        total=attribution(x,rule,'all')
        np.testing.assert_allclose(total['net'],logs[rule].net.sum(),atol=1e-7)
        cuts.append(total)
        cuts.extend(attribution(a,rule,y) for y,a in x.groupby(x.day.str[:4]))
    run40.save(pd.DataFrame(cuts),'okx_filters')
    t=pd.DataFrame(runs)
    run40.save(t,'okx_runs')
    out=t.query('bp==7 and omit==0').set_index('rule')[['n','net','dd','ex5']].copy()
    for col,test,metric in [('double','bp==14 and slip==0 and omit==0','net'),
        ('ex2025','omit==2025 and bp==7','net'),('stress','omit==2025 and slip==50','ex5')]:
        out[col]=t.query(test).set_index('rule')[metric]
    old=pd.read_csv('../m1540/summary.csv').set_index('rule').drop(index='reentry')
    np.testing.assert_allclose(out.loc[old.index],old[out.columns],atol=1e-7)
    for k,z in logs.items():
        for name,value in run40.interval(ref,z,False).items():out.loc[k,name]=value
    for key in ('net','dd','stress'):
        out[key+'_rank']=out[key].rank(ascending=key=='dd',method='min').astype(int)
    out=out.sort_values('net_rank')
    run40.save(out.reset_index(),'okx_ranking')
    return out


if __name__=='__main__':
    print(run(run40.inputs(*map(Path,sys.argv[1:]))).round(3).to_string())
