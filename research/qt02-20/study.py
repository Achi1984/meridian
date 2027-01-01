"""QT02–20, frozen offline diagnostics. No order routing."""
import csv
import json
from hashlib import sha256
from pathlib import Path
import numpy as np
import pandas as pd
from benchmark import cases
from trader import START, COST
from phase46 import classify
from mt56 import report as mt_report

SEED = 20270101
COUNT = 10000
MODELS = ['RE134','RE81']


def levels(values):
    x = np.asarray(values, dtype=float)
    if x.ndim != 1 or len(x) < 2 or not np.isfinite(x).all() or min(x) <= 0:
        raise ValueError('invalid equity')
    return x


def warnings(values):
    x = levels(values)
    alarm = (1 - x / np.maximum.accumulate(x))[:-1] >= .05
    pnl = np.diff(x)
    return dict(intervals=len(pnl), down=int(sum(pnl < 0)), warned=int(sum(alarm)),
                hits=int(sum(alarm & (pnl < 0))), missed=int(sum(~alarm & (pnl < 0))),
                false_alarms=int(sum(alarm & (pnl >= 0))),
                recovery_days=int(sum(alarm & (pnl > 0))),
                recovery_usd=float(pnl[alarm & (pnl > 0)].sum()))


def metric(x, years):
    x = levels(x)
    return dict(end_usd=x[-1], cagr_pct=100*((x[-1]/START)**(1/years)-1),
                dd_pct=100*max(1-x/np.maximum.accumulate(x)),
                annual_vol_pct=100*np.std(x[2:]/x[1:-1]-1,ddof=1)*np.sqrt(252))


def full(prices, fee):
    x = levels(prices)
    held = START/(1+fee)*x/x[0]
    fees = fee*(held[0]+held[-1])
    held[-1] *= 1-fee
    return np.r_[START, held], fees


def controls(nav):
    # First factor includes opening charge. Use the same random masks across
    # cost and delay settings for a given history length. No switching fee.
    ends = nav.groupby(nav.index.to_period('M')).last().to_numpy()
    factors = ends/np.vstack(([START, START], ends[:-1]))
    rng = np.random.Generator(np.random.PCG64(SEED))
    masks = rng.integers(0,2,size=(COUNT,len(ends)),dtype=np.int8)
    terminal = START*np.prod(np.where(masks==0,factors[:,0],factors[:,1]),axis=1)
    if not np.isfinite(terminal).all():
        raise ValueError('bad control')
    low,med,high = np.percentile(terminal,[5,50,95])
    return dict(months=len(ends),paths=COUNT,p05_usd=low,median_usd=med,p95_usd=high,
                ge_re134=int(sum(terminal >= ends[-1,0]-1e-9)))


def analyze():
    groups = {}
    for (era,cost,lag,m),events in cases():
        active = next(i for i,e in enumerate(events) if e['signal_date'])
        frame = pd.DataFrame(events)
        frame.index = pd.to_datetime(frame.date)
        groups.setdefault((era,cost,lag),{})[m] = (frame,active)
    if len(groups) != 8:
        raise ValueError('missing scenarios')
    outputs = {k:[] for k in ('portfolio','phase','warning','pair','controls')}
    for (era,cost,lag),data in groups.items():
        key = dict(era=era,cost=cost,lag=lag)
        a,b = (data[m][0] for m in MODELS)
        if not a.index.equals(b.index) or data['RE134'][1]!=data['RE81'][1]:
            raise ValueError('asynchronous series')
        start = data['RE134'][1]
        nav = pd.DataFrame({m:data[m][0].equity for m in MODELS}).iloc[start:]
        years = (nav.index[-1]-nav.index[0]).days/365.2425
        r = nav.pct_change(fill_method=None).iloc[1:]
        phase = classify(b.close).reindex(r.index)
        if phase.isna().any():
            raise ValueError('unknown phase')
        for label,seg in r.groupby(phase):
            # Contributions in log percentage points, additive excluding entry.
            totals = np.log1p(seg).sum()*100
            outputs['phase'].append(dict(**key,phase=label,days=len(seg),
                re134_log=totals.RE134,re81_log=totals.RE81,delta_log=totals.RE134-totals.RE81))
        outputs['pair'].append(dict(**key,days=len(r),corr=r.RE134.corr(r.RE81),
            common_loss_days=int(((r.RE134<0)&(r.RE81<0)).sum()),
            loss134=int((r.RE134<0).sum()),loss81=int((r.RE81<0).sum())))
        costs = []
        for m in MODELS:
            frame = data[m][0].iloc[start:]
            costs.append(float(frame.fee.sum()))
            x = np.r_[START,frame.equity]
            y,paid = full(frame.close,COST[cost])
            for kind,path,fees in [('QT01',x,costs[-1]),('full',y,paid)]:
                outputs['portfolio'].append(dict(**key,model=m,kind=kind,
                    fees_usd=fees,**metric(path,years)))
            outputs['warning'].append(dict(**key,model=m,**warnings(x)))
        mix = np.r_[START,nav.mean(axis=1)]
        outputs['portfolio'].append(dict(**key,model='half_each',kind='fixed_initial',
            fees_usd=sum(costs)/2,**metric(mix,years)))
        outputs['controls'].append(dict(**key,**controls(nav)))
    return {k:pd.DataFrame(v) for k,v in outputs.items()}


def stats(nets):
    v = np.asarray(nets,dtype=float)
    if v.ndim!=1 or len(v)<4 or not np.isfinite(v).all():
        raise ValueError('bad trades')
    x = levels(np.r_[START,START+v.cumsum()])
    run = longest = 0
    for p in v:
        run = run+1 if p<0 else 0
        longest = max(longest,run)
    return dict(net=float(v.sum()),without_top3=float(np.sort(v)[:-3].sum()),
                longest_loss=longest,dd=float(max(1-x/np.maximum.accumulate(x))))


def ledger():
    path = Path('exits.csv')
    if sha256(path.read_bytes()).hexdigest()!='08aacc011cd93e7a39089e240f2a50c62a2453c836ee959d89a1558cf7c7b507':
        raise ValueError('changed TS51')
    with path.open() as f:
        rows = [r for r in csv.DictReader(f) if r['strategy_id']=='algo-120/V12.61']
    times = [int(r['exit_ms']) for r in rows]
    if times!=sorted(set(times)):
        raise ValueError('duplicate or unordered exits')
    net = np.array([float(r['net']) for r in rows])
    fees = np.array([float(r['entry_fee'])+float(r['exit_fee']) for r in rows])
    gross = np.array([float(r['gross'])-float(r['funding_paid']) for r in rows])
    if not np.allclose(net,gross-fees,rtol=0,atol=1e-9) or min(fees)<0:
        raise ValueError('net reconciliation')
    return net,net-fees


def main():
    outputs = analyze()
    net,stress = ledger()
    mt = mt_report()
    evidence = dict(algo_closed=len(net),algo_base=stats(net),algo_stress=stats(stress),
        mt={k:mt[k] for k in ['as_of','prior_day_revisions','expected_cells','recorded_cells',
                              'financing_paid','corrected_historical_net']},
        prospective_result=None, pooled_account=None)
    for k,frame in outputs.items():
        frame.to_csv(k+'.csv',index=False,float_format='%.9f')
    Path('evidence.json').write_text(json.dumps(evidence,indent=2,allow_nan=False)+'\n')


if __name__=='__main__':
    main()
