"""QT81–100. Historical diagnostics only. Fixed rules in issue #3493."""
from hashlib import sha256
from pathlib import Path
import json
import numpy as np
import pandas as pd
from portfolio import pairs
from kelly import fraction
from stability import path_metrics

MODELS=['residual','raw']
PINS={'weeks.csv':'0f63e9bc0bd2878b089d6d9cdffcdcfbed1afbb0c21313c6391060f7154f4a5f',
      '../qt41-60/targets.csv':'b0303f24bab7468c6a6355bb999e9ab471cc2c5bb33daabe620296c113e4f697',
      '../qt61-80/accounts.csv':'b0a64c349682571b665ffa90930fe8e88df8c04b91577d8b60de20debf9bbbb2',
      'snapshots.json':'b19ff5367e285c7a343c43120f4193187515fd9d658d1b6466ae12464c558ee8'}


def history():
    for path,pin in PINS.items():
        if sha256(Path(path).read_bytes()).hexdigest()!=pin:
            raise ValueError('input changed '+path)
    w=pd.read_csv('weeks.csv',parse_dates=['entry'])
    frames={}
    for m in MODELS:
        x=w.loc[w.model==m].set_index('entry').drop(columns='model')
        if not x.index.equals(pd.date_range('2024-01-02',periods=53,freq='7D',tz='UTC')):
            raise ValueError('incomplete history')
        np.testing.assert_allclose(x.net,x.gross-x.funding_paid-x.execution,atol=1e-12,rtol=0)
        np.testing.assert_allclose(x.net,x.long_net+x.short_net,atol=1e-12,rtol=0)
        frames[m]=x
    if len(w)!=106:
        raise ValueError('unexpected models')
    return frames


def trend(nav,plan):
    # First close to next first close. First month has no previous-month return here.
    starts=nav.loc[~nav.index.to_period('M').duplicated()]
    signal=plan.reindex(starts.index[:-1])
    if not signal.isin([0,1]).all():
        raise ValueError('missing BTC state')
    r=starts.pct_change(fill_method=None).iloc[1:].copy()
    r.index=signal.index
    return r.assign(trend=signal.astype(int),end=starts.index[1:])


def align(nav,entries):
    if (str(entries.tz)!='UTC' or not nav.index.is_monotonic_increasing or nav.index.has_duplicates
            or not len(entries) or not entries.equals(pd.date_range(entries[0],periods=len(entries),freq='7D'))):
        raise ValueError('unmatched times')
    boundaries=entries.tz_localize(None)
    boundaries=boundaries.append(pd.DatetimeIndex([boundaries[-1]+pd.Timedelta(days=7)]))
    i=nav.index.searchsorted(boundaries,side='left')-1
    if min(i)<0 or not (np.diff(i)>0).all() or max((boundaries-nav.index[i]).days)>4:
        raise ValueError('missing or stale mark')
    marks=nav.iloc[i]
    out=marks.pct_change(fill_method=None).iloc[1:].copy()
    out.index=entries
    return out.assign(start_mark=marks.index[:-1],end_mark=marks.index[1:])


def metrics(a,b):
    x=np.asarray([a,b],float)
    if x.ndim!=2 or not x.size or not np.isfinite(x).all() or x.min()<=-1:
        raise ValueError('invalid series')
    curves=np.cumprod(1+x,axis=1)
    mix=curves.mean(axis=0)
    dd=1-mix/np.maximum(1,np.maximum.accumulate(mix))
    _,solo=path_metrics(x)
    return dict(common_losses=int(np.all(x<0,axis=0).sum()),end_usd=1000*mix[-1],
                dd_pct=100*max(dd),model_dd_pct=100*solo[0],momentum_dd_pct=100*solo[1],
                correlation=float(np.corrcoef(x)[0,1]) if min(x.std(axis=1)) else None)


def factors(r):
    r=np.asarray(r,float)
    if r.ndim!=1 or not np.isfinite(r).all() or (r<=-1).any():
        raise ValueError('invalid returns')
    return np.array([np.nan if i<31 else fraction(r[:i-1])/4 for i in range(len(r))])


def size(r):
    f=factors(r)
    mask=np.isfinite(f)
    if not mask.any():
        raise ValueError('insufficient history')
    weights=f[mask]
    z=np.asarray(r)[mask]
    matrix=np.vstack([z*weights,z*.25,z*weights.mean()])
    end,dd=path_metrics(matrix)
    return [dict(method=m,n=len(z),end_usd=1000*e,dd_pct=100*d,avg_factor=w)
            for m,e,d,w in zip(['kelly','fixed','matched'],end,dd,[weights.mean(),.25,weights.mean()])]


def momentum(frames):
    summaries,kelly,weekly=[],[],[]
    for m,x in frames.items():
        for label in ('net','stress'):
            r=x[label]
            end,dd=path_metrics([r])
            rest=r.drop(r.nlargest(5).index)
            row=dict(model=m,case=label,n=len(r),end_usd=1000*end[0],dd_pct=100*dd[0],
                     without_best5=1000*np.prod(1+rest),positive=int((r>0).sum()))
            if label=='net':
                previous=1000*(1+r).cumprod().shift(1,fill_value=1)
                row.update({name+'_usd':sum(previous*x[name]) for name in
                            ['long_net','short_net','gross','execution','funding_paid']})
            summaries.append(row)
            kelly.extend(dict(model=m,case=label,**item) for item in size(r))
            for i,(date,v,f) in enumerate(zip(r.index,r,factors(r))):
                weekly.append(dict(entry=date,model=m,case=label,available=max(i-1,0),
                                   return_decimal=v,factor=f))
    return dict(momentum=summaries,kelly=kelly,weekly=weekly)


def analyze():
    frames=history()
    tables=momentum(frames)
    tables.update(trend=[],monthly=[],diversification=[],marks=[])
    plan=pd.read_csv('../qt41-60/targets.csv',parse_dates=['first_open'])
    for (era,cost,lag),nav in pairs():
        key=dict(era=era,cost=cost,lag=lag)
        states=plan[plan.era==era].set_index('first_open').trend
        r=trend(nav,states)
        tables['monthly'].extend(dict(**key,start=t,**row) for t,row in r.to_dict('index').items())
        for flag,seg in r.groupby('trend'):
            a,b=seg.RE134,seg.RE81
            tables['trend'].append(dict(**key,btc_target_usd=50*flag,months=len(seg),
                mean134_pct=100*a.mean(),mean81_pct=100*b.mean(),
                advantage_bp=10000*(a-b).mean(),ahead=int((a>b).sum())))
        if era!='late':
            continue
        aligned=align(nav,frames['raw'].index)
        tables['marks'].extend(dict(**key,entry=t,**row) for t,row in aligned.to_dict('index').items())
        for m,x in frames.items():
            label='net' if cost=='base' else 'stress'
            for model in nav.columns:
                tables['diversification'].append(dict(**key,model=model,momentum=m,
                    **metrics(aligned[model],x[label])))
    return {k:pd.DataFrame(v) for k,v in tables.items()}


def eligibility():
    a=pd.read_csv('../qt61-80/accounts.csv')
    s=json.loads(Path('snapshots.json').read_text())
    algo=s['v12-algo-120']
    old=a[a.strategy_id=='algo-120/V12.61'].iloc[0]
    if (len(a)!=155 or not a.strategy_id.is_unique or a.operational.any() or
        algo['closed']!=old.closed or abs(algo['net']-old.net)>1e-6 or
        not algo['flat'] or algo['live'] or s['paper-dashboard-data']['financing_records']):
        raise ValueError('new evidence requires reconciliation')
    return dict(account_status={str(k):int(v) for k,v in a.status.value_counts().items()},
                algo_closed=algo['closed'],algo_size=None,mt_net=None,combined_live_size=None)


if __name__=='__main__':
    data=analyze()
    result=eligibility()
    for k,v in data.items():
        v.to_csv(k+'.csv',index=False,float_format='%.10g')
    Path('eligibility.json').write_text(json.dumps(result,indent=2)+'\n')
