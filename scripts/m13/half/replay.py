"""Frozen offline comparisons #2369. No broker or scheduler."""
from datetime import date,timedelta
from pathlib import Path
import tempfile, os, sys, csv, gzip, json
import pandas as pd
import numpy as np
from shared import simulate
from claude.reference import net

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path[:0]=[str(ROOT/p) for p in ['seven','risk','regime']]
import study
from inputs import load
from rules import triggers
from register import holm, weekly, test_matrix


def young():
    cwd=Path.cwd()
    with tempfile.TemporaryDirectory() as tmp:
        try:
            os.chdir(tmp)
            for path in [ROOT/'seven/raw.sha256',*(ROOT/'seven').glob('raw*.gz')]:
                Path(path.name).symlink_to(path)
            data=study.inputs()
        finally:
            os.chdir(cwd)
    if len(data)!=185:
        raise ValueError('incomplete young cohort')
    return data


def seven(data,mode):
    result=[]
    for r in data:
        s=study.signal(r,'squeeze' if mode=='full' else 'base')
        s.age=7
        s.alarm=None
        s.part=r.alarm if mode=='half' else None
        result.append(s)
    return result


def sixty():
    all_signals,daily=load(ROOT)
    with open(ROOT/'events2329.csv') as f:
        wanted={(r['coin'],date.fromisoformat(r['day'])) for r in csv.DictReader(f)
                if r['age']=='60' and r['phase']=='down'}
    group={(s.coin,s.day):s for s in all_signals if (s.coin,s.day) in wanted}
    for i in range(8):
        with gzip.open(ROOT/f'dyn/raw{i}.gz','rt') as f:
            for c,d,bars,*_ in map(json.loads,f):
                s=group.get((c,date.fromisoformat(d)))
                if s is not None:
                    s.age=60
                    s.side=-1
                    s.alarm=None
                    s.part=triggers(np.asarray(bars),s.vol)[1]
                    s.stop=s.stops['vol']
    if len(group)!=162:
        raise ValueError('unexpected MP cohort')
    return list(group.values()),daily,len(wanted)-len(group)


def verify(signals,ledger,bp):
    lookup={(s.coin,s.day):s for s in signals}
    for r in ledger:
        s=lookup[r['coin'],r['day']]
        t,final,why=s.stop
        part=s.part if s.part is not None and 0<s.part<t else None
        if (t,why,part)!=(r['minutes'],r['reason'],r['partial']):
            raise ValueError('unexpected exit or book breach, review separately')
        args=() if part is None else (s.price[part],s.funding[part])
        expected=net(r['amount'],bp/10000,final,s.funding[t],*args)
        np.testing.assert_allclose(expected,[r['net'],r['fees'],r['funding']],rtol=0,atol=1e-8)


def run():
    data=young()
    old,daily,gaps=sixty()
    print('MP excluded',gaps)
    rows=[]
    vectors=[]
    fills=[]
    for mode in ['base','full','half','joint']:
        signals=seven(data,mode)+(old if mode=='joint' else [])
        for bp in [10,20]:
            stats,ledger=simulate(signals,daily,bp)
            verify(signals,ledger,bp)
            f=pd.DataFrame(ledger)
            if mode in ('base','full'):
                ref=pd.read_csv(ROOT/'seven/results.csv')
                ref=ref[(ref['mode']==('base' if mode=='base' else 'squeeze'))&(ref.bp==bp)].iloc[0]
                for k in ['n','net','dd_pct','worst','ex5','over_plan']:
                    np.testing.assert_allclose(stats[k],ref[k],rtol=0,atol=1e-7)
            else:
                fills.extend(dict(mode=mode,bp=bp,**r) for r in ledger)
                if bp==10:
                    vectors.append(weekly(f.day,f.net))
            cut=date(2024,1,1)
            rows.append(dict(mode=mode,bp=bp,**stats,early=f.net[f.day<cut-timedelta(days=5)].sum(),
                       late=f.net[f.day>=cut].sum(),partial=f.partial.notna().sum(),
                       funding=f.funding.sum(),fees=f.fees.sum(),n60=(f.age==60).sum(),
                       net60=f.net[f.age==60].sum(),missing=gaps if mode=='joint' else 0))
    t,p=test_matrix(np.column_stack(vectors))
    history=pd.read_csv(ROOT/'seven/family.csv')[['id','p']]
    if len(history)!=93:
        raise ValueError('prior tests')
    family=pd.concat([history,pd.DataFrame(dict(id=['half7','joint7_60'],p=p))],ignore_index=True)
    family['holm95']=holm(family.p.values)
    for i,(a,b) in enumerate(zip(rows[4::2],rows[5::2])):
        adj=family.holm95.iloc[93+i]
        a.update(t=t[i],p=p[i],holm95=adj,bonf=min(1.,95*p[i]),passes=bool(t[i]>3 and adj<=.05 and
                 95*p[i]<=.05 and b['ex5']>0 and all(r['n']>=100 and min(r['early'],r['late'])>0
                 and not r['missing'] and r['dd_pct']<15 and not r['liquidations'] and not r['halted'] for r in (a,b))))
    for name,df in [('family',family),('results',pd.DataFrame(rows)),('ledger',pd.DataFrame(fills))]:
        df.to_csv(HERE/(name+'.csv'),index=False,float_format='%.11f')


if __name__=='__main__':
    run()
