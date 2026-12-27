"""Cross-check new schedules and replay benchmark scores from earlier PRs."""
from run111 import inputs,r,s,STYLES,ROT,build,target,style,reserve
import numpy as np
import pandas as pd


def continuity():
    result = pd.read_csv('scores.csv')
    old = pd.read_csv('../re7680/results.csv')
    old = old[old.model.isin(['RE76','RE77','RE78','RE79']) | ((old.asset=='TRIO')&(old.model=='hold'))].copy()
    old.loc[old.asset!='TRIO','model'] += '_'+old.loc[old.asset!='TRIO','asset']
    m = pd.read_csv('../re101110/main.csv').query("source=='coinbase'").copy()
    m['era'] = np.where(m.start.str.startswith('2015'),'early','late')
    history = pd.concat([old,pd.read_csv('../re8190/results.csv').query(
        "mode=='raw' and model in ['RE82','RE83','RE84','RE86','RE87']"),
        pd.read_csv('../re91100/results_91.csv'),m])
    keys = ['era','model','lag','cost']
    fields = ['net','cagr','dd','vol','calmar','fees']
    x = history.set_index(keys)[fields].sort_index()
    y = result.set_index(keys).loc[x.index,fields]
    assert len(x)==200 and x.index.is_unique
    np.testing.assert_allclose(x,y,atol=1e-5,rtol=0.)
    print('matched historical accounts',len(x))


def references():
    import paper,weights,momentum,reserve as bond
    c,o,rate,px,b,fx = inputs()
    count = 0
    for start,end in s.ERAS.values():
        dates = c.loc[start:end].index
        orders,levels = s.schedules(c.SPY,dates,b)
        m = c.index.get_indexer(dates[list(levels)])-1
        _,bread = s.paths(c.SPY,m,b.reindex(c.index[m]).tolist())
        trend = r.flags(px).loc[dates[list(levels)]].tolist()
        schedules,log = build(c,dates,levels)
        for j,(i,q) in enumerate(levels.items()):
            for name in ('RE102','RE103'):
                args = name,q,bread[j],trend[j]
                np.testing.assert_allclose(target(*args),paper.targets(*args),rtol=0.,atol=1e-10)
            for ticker in STYLES.values():
                assert style(ticker)==weights.targets(ticker)
            assert list(reserve(q).values())==bond.weights(q)
            x = c[ROT].iloc[m[j]-252:m[j]+1]
            assert momentum.top(x.to_dict('list'))==list(log[j][2:4])
            count += 1
    print('monthly checks',count)


if __name__=='__main__':
    continuity()
    references()
