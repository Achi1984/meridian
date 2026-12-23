"""Frozen offline factorial study #2352. Run here with path to #2348 input root."""
import csv,gzip,json,sys
from itertools import product
from pathlib import Path
from datetime import date,timedelta
from collections import Counter
import numpy as np
from rules import triggers,schedule
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'selection'))
from study import write,load,simulate,read_features

def prepare(root,reference=None):
    signals,daily=load(root)
    lookup={(s.coin,str(s.day)):s for s in signals}
    btc={}
    times={}
    for i in range(8):
        with (root/f'days{i}.csv').open() as f:
            for c,d,x,_,v in csv.reader(f):
                if c=='BTCUSDT' and float(v)>0: btc[date.fromisoformat(d)]=float(x)
        with gzip.open(root/'dyn'/f'raw{i}.gz','rt') as f:
            for c,d,bars,*_ in map(json.loads,f):
                s=lookup[c,d]
                times[c]=triggers(np.asarray(bars),s.vol)
                if reference:
                    assert times[c]==tuple(reference(bars,s.vol)),(c,times[c],reference(bars,s.vol))
    assert len(times)==len(signals)==549
    bear={s.coin:btc[s.day-timedelta(days=1)] < .95*btc[s.day-timedelta(days=31)] for s in signals}
    with open(root/'events2329.csv') as f:
        labels={r['coin']:r['phase'] for r in csv.DictReader(f) if r['age']=='60'}
    assert all(v==(labels[c]=='down') for c,v in bear.items())
    return signals,daily,bear,times,read_features(root)

def intervals(calendar):
    data=np.array(list(calendar.values()))
    n=data.shape[1]
    starts=np.random.default_rng(1320).integers(n,size=(10000,(n+3)//4))
    ids=((starts[:,:,None]+np.arange(4))%n).reshape(len(starts),-1)[:,:n]
    out={}
    for mode,y in zip(calendar,data):
        delta=y-data[0]
        lo,hi=np.quantile(delta[ids].sum(axis=1),[.025/7,1-.025/7])
        out[mode]=dict(delta=delta.sum(),low=lo,high=hi)
    return out

def run(signals,daily,bear,times,features):
    with open('../selection/accounts.csv') as f:
        old={(r['block'],int(r['bp'])):r for r in csv.DictReader(f) if r['mode']=='base'}
    cut=date(2024,1,1)
    groups={'full':signals,'early':[s for s in signals if s.day+timedelta(days=5)<cut],
            'late':[s for s in signals if s.day>=cut]}
    idx={}; calendar={}; summary=[]
    for phase,squeeze,half in product([False,True],repeat=3):
        mode=''.join(k for k,v in zip('MSP',(phase,squeeze,half)) if v) or 'base'
        def exits(s,t,price,why):
            return schedule(s,t,price,why,times[s.coin],squeeze,half)
        for block,all_signals in groups.items():
            cohort=[s for s in all_signals if not phase or bear[s.coin]]
            for bp in (10,20):
                r,trades=simulate(cohort,daily,'vol',False,bp,exits=exits)
                if mode=='base':
                    for k in ('n','net','dd_pct','worst','ex5','over_plan','max_margin'):
                        assert abs(float(old[block,bp][k])-r[k])<1e-7
                for t in trades:
                    expected=t['amount']*(1-t['exit_ratio'])+t['funding']-t['fees']-t['penalty']
                    assert abs(expected-t['net'])<1e-8
                row=dict(mode=mode,block=block,bp=bp,eligible=len(cohort),
                         alarms=sum(t['reason']=='squeeze' for t in trades),
                         halves=sum(t['partial'] is not None for t in trades),
                         over_pct=100*r['over_plan']/r['n'],**r)
                idx[mode,block,bp]=row
                summary.append(row)
                if block=='full' and bp==10:
                    weeks=Counter()
                    for t in trades:
                        t['prior_oi_pct']=features[t['coin'],t['day']][0]
                        weeks[t['day']-timedelta(days=t['day'].weekday())]+=t['net']
                    calendar[mode]=[weeks[date(2021,11,29)+timedelta(weeks=i)] for i in range(262)]
                    assert abs(sum(calendar[mode])-r['net'])<1e-7
                    write('ledger_'+mode+'.csv',trades)
    ci=intervals(calendar)
    for mode in calendar:
        passed=ci[mode]['low']>0
        for block in groups:
            a,b=idx[mode,block,10],idx[mode,block,20]
            ref=idx['base',block,10]
            if block!='full':
                passed &= a['net']>ref['net'] and a['dd_pct']<=ref['dd_pct']
            passed &= b['ex5']>0 and all(x['n']>=50 and x['net']>0 and not x['halted'] and not x['liquidations'] for x in (a,b))
        ci[mode]['candidate']=bool(passed)
    write('accounts.csv',summary)
    write('paired.csv',[dict(mode=k,**v) for k,v in ci.items()])

if __name__=='__main__':
    ref=None
    if len(sys.argv)>2:
        sys.path.insert(0,sys.argv[2])
        from reference import triggers as ref
    run(*prepare(Path(sys.argv[1]),ref))
