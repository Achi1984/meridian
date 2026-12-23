"""Offline only. Run from this directory, next to ../risk from #2348."""
import csv,sys,math,json,hashlib
from pathlib import Path
from datetime import date,timedelta
from collections import Counter
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'risk'))
from account import simulate
from inputs import load

def read_features(root):
    out={}
    for i in range(8):
        with (root/f'extra{i}.jsonl').open() as f:
            for c,d,a,b,depth,rates in map(json.loads,f):
                prior=[(h,v) for h,_,v,_ in rates if -24<=h<0]
                out[c,date.fromisoformat(d)]=(100*(b/a-1) if a and b else None,
                                            max(prior)[1]*10000 if prior else None)
    return out

def selector(features,rank,guard):
    def select(batch,blocks):
        keep=[]
        for s in batch:
            if guard:
                oi,f=features[s.coin,s.day]
                if not all(x is not None and math.isfinite(x) for x in (oi,f)):
                    blocks['missing']+=1
                    continue
                if oi>0 and f<0:
                    blocks['squeeze']+=1
                    continue
            keep.append(s)
        def key(s):
            depth=s.depth if rank and s.depth and math.isfinite(s.depth) and s.depth>0 else 0
            return -depth,s.coin
        return sorted(keep,key=key)
    return select

def write(path,rows):
    with open(path,'w') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        for row in rows:
            w.writerow({k:round(v,8) if isinstance(v,float) else v for k,v in row.items()})

def bootstrap(series):
    a=np.array(series)
    n=a.shape[1]
    starts=np.random.default_rng(1313).integers(n,size=(10000,(n+3)//4))
    ids=((starts[:,:,None]+np.arange(4))%n).reshape(len(starts),-1)[:,:n]
    return np.array([x[ids].sum(axis=1) for x in a])

def analyze(signals,daily,features):
    results=[]; weekly=[]; details=[]; stats=[]
    cut=date(2024,1,1)
    with open('../risk/results.csv') as f:
        baseline={(r['block'],int(r['bp'])):r for r in csv.DictReader(f)
                  if r['rule']=='vol' and r['depth_weight']=='False'}
    modes=['base','depth','guard','both']
    for block,subset in [('full',signals),('early',[s for s in signals if s.day+timedelta(days=5)<cut]),
                         ('late',[s for s in signals if s.day>=cut])]:
        series=[]; base=set()
        for mode in modes:
            choose=selector(features,mode in ('depth','both'),mode in ('guard','both'))
            for bp in (10,20):
                r,trades=simulate(subset,daily,'vol',False,bp,choose)
                if mode=='base':
                    ref=baseline[block,bp]
                    for k in ('n','net','dd_pct','worst','ex5','over_plan'):
                        assert abs(float(ref[k])-r[k])<1e-7
                r['over_rate']=r['over_plan']/r['n']
                r['excess']=sum(max(0,-t['net']-t['planned']) for t in trades)
                results.append(dict(mode=mode,block=block,bp=bp,**r))
                if bp!=10: continue
                w=Counter()
                for t in trades:
                    w[t['day']-timedelta(days=t['day'].weekday())]+=t['net']
                if block!='full': continue
                start=date(2021,11,29)
                weeks=[start+timedelta(weeks=i) for i in range((date(2026,11,30)-start).days//7+1)]
                y=[w[d] for d in weeks]
                assert abs(sum(y)-r['net'])<1e-7
                series.append(y)
                names={t['coin'] for t in trades}
                assert len(names)==len(trades)
                if mode=='base': base=names
                for t in trades:
                    details.append(dict(mode=mode,day=t['day'],coin=t['coin'],net=t['net'],planned=t['planned']))
                stats.append(dict(mode=mode,added=len(names-base),removed=len(base-names),
                    top5_share=sum(sorted(y)[-5:])/sum(max(0,x) for x in y)))
        if block=='full':
            draws=bootstrap(series)
            for i,s in enumerate(stats):
                delta=draws[i]-draws[0]
                s['lo'],s['hi']=np.quantile(draws[i],[.025,.975])
                s['delta']=sum(series[i])-sum(series[0])
                s['diff_lo'],s['diff_hi']=np.quantile(delta,[.025,.975])
                s['adj_lo'],s['adj_hi']=np.quantile(delta,[.025/3,1-.025/3])
            weekly=[dict(monday=d,**dict(zip(modes,v))) for d,v in zip(weeks,zip(*series))]
    idx={(r['mode'],r['block'],r['bp']):r for r in results}
    for r in results:
        m=r['mode']
        r['candidate']=m!='base' and all(
            t['n']>=50 and t['net']>0 and not t['halted'] and not t['liquidations']
            and (t['bp']==10 or t['ex5']>0)
            and (t['block']=='full' or t['bp']==20 or
                 (t['net']>idx['base',t['block'],10]['net'] and
                  t['over_rate']<=idx['base',t['block'],10]['over_rate']))
            for t in results if t['mode']==m)
    for name,rows in [('accounts',results),('weeks',weekly),('uncertainty',stats),('entries',details)]:
        write(name+'.csv',rows)

if __name__=='__main__':
    root=Path(sys.argv[1])
    analyze(*load(root),read_features(root))
