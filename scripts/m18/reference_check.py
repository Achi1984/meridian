"""With Claude's separate m18_reference on PYTHONPATH. Same cutoffs, no reselection."""
from study import read,guard
import m18_ref as ref
import pandas as pd
import numpy as np
from pathlib import Path
import sys
import subprocess

def volume_sensitivity():
    guard()
    sys.path.insert(0,'src')
    from select30 import EXCLUDED
    ds=[read(f'src/days{i}.csv',names=['c','day','o','z','v']) for i in range(8)]
    d=pd.concat(ds)
    d=d[(d.day!='missing')&d.c.str.endswith('USDT')].drop_duplicates()
    d.day=pd.to_datetime(d.day)
    v=d.set_index(['day','c']).v.astype(float).unstack().reindex(pd.date_range('2021-09-01','2026-11-30'))
    r=v.where(v>0).rolling(7).sum().shift(2).drop(columns=[c for c in v if c[:-4] in EXCLUDED])
    basket=r.rank(axis=1,ascending=False,method='first')<=200
    vbar=(v.shift(2)/v.shift(3).rolling(20).mean()).where(basket).median(axis=1)
    q=read('events18.csv',parse_dates=['day'])
    q['vbar']=q.day.map(vbar)
    for x in q.itertuples():
        assert ref.long_rule(x.B,x.E,x.C,x.R)==x.long
        assert ref.short_rule(x.B,x.E,x.C,x.R)==x.short
        assert ref.pause_rule(x.V,x.C,x.E)==x.pause
    q['pause2']=[ref.pause_rule(x.vbar,x.C,x.E) for x in q.itertuples()]
    print('pause differences',sum(q.pause!=q.pause2),sum(q.pause),sum(q.pause2))
    dest=Path('sensitivity18')
    dest.mkdir(exist_ok=True)
    for f in ('series','meta'):
        guard()
        if not (dest/f).exists():(dest/f).symlink_to(Path(f).resolve())
    q[['id','long','short','pause2']].astype(int).to_csv(dest/'flags',sep=' ',header=False,index=False)
    guard()
    with open(dest/'accounts.csv','w') as stream:
        subprocess.run([Path(sys.argv[1]).resolve()],cwd=dest,stdout=stream,check=True)
    u=read(dest/'accounts.csv').query('m<0 and rule==2')
    u.to_csv('sensitivity.csv',index=False)
    print(u.round(3).to_string(index=False))

def contrasts():
    t=read('tests.csv')
    p=ref.holm(t.p.to_dict())
    assert np.allclose(t.holm,[p[i] for i in range(48)])
    q=read('events18.csv').merge(read('../m18oi/oi.csv'),on='id',how='left')
    for r in t[t.unit=='signal'].itertuples():
        y=q[q.block==r.block]
        flags={'direction':y.long if r.side=='L' else y.short,'keep':~y.pause,
          'B':y.B>.5,'V':y.V>1,'R':y.R>0,'E>C':y.E>y.C,'C':y.C>0,'E':y.E>0,
          'F':(y.F>0).where(y.F.notna()),'O':(y.oi>0).where(y.oi.notna())}
        z=ref.contrast(list(zip(flags[r.gate],y[r.side])))
        assert np.isclose(z,r.delta),(r.gate,r.side,r.block,z,r.delta)
    print('40 contrasts and 48 Holm values verified')
if __name__=='__main__':
    guard()
    if len(sys.argv)>1:volume_sensitivity()
    contrasts()
