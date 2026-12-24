"""Public tape coverage is a diagnostic only, never a trade filter."""
from pathlib import Path
import numpy as np
import pandas as pd
from flows import ledger

HERE=Path(__file__).resolve().parent


def participation(notional,price_contracts,face):
    if not all(np.isfinite(v) and v>0 for v in (notional,price_contracts,face)):
        return np.nan
    return 100*notional/(price_contracts*face)


def run():
    data=pd.DataFrame(ledger())
    logs=data[(data['mode']=='funding')&(data.scenario=='normal')]
    cols=['coin','day']
    tape=pd.read_csv(HERE/'prints.csv')
    if len(tape)!=185 or tape.duplicated(cols).any():
        raise ValueError('incomplete entry probe')
    checked=logs.merge(tape,on=cols,how='left',validate='1:1')
    if len(checked)!=138 or checked.status.isna().any():
        raise ValueError('incomplete account coverage')
    e=pd.read_csv(HERE/'interventions.csv').merge(checked[cols+['amount']],on=cols,validate='1:1')
    if len(e)!=16:
        raise ValueError('intervention coverage')
    entries=tape.merge(e[cols],on=cols,validate='1:1').assign(leg='entry',minute=0)
    all_rows=pd.concat([entries,pd.read_csv(HERE/'windows.csv')],ignore_index=True)
    if len(all_rows)!=48 or all_rows.duplicated(cols+['leg']).any():
        raise ValueError('leg coverage')
    specs=pd.read_csv(HERE/'contracts.csv')
    windows=all_rows.merge(e,on=cols,validate='m:1').merge(specs,on='coin',how='left',validate='m:1')
    records=[]
    for r in windows.itertuples():
        minute,ratio={'entry':(0,1.),'partial':(r.partial_min,r.partial_ratio/2),
                      'exit':(r.exit_min,r.final_ratio/2)}[r.leg]
        if minute!=r.minute:
            raise ValueError('timestamp mismatch')
        observed=r.status=='observed'
        if observed and not (r.prints>0 and 0<r.active_minutes<=60 and r.price_contracts>0):
            raise ValueError('bad archive')
        size=float(r.amount)*ratio
        pct=participation(size,r.price_contracts,r.launch_face) if observed else np.nan
        age=(pd.Timestamp(r.day,tz='UTC')-pd.to_datetime(r.launch_utc,utc=True))/pd.Timedelta(days=1)
        records.append(dict(coin=r.coin,day=r.day,leg=r.leg,status=r.status,age_days_at_entry=age,
            okx_calendar_day7=(int(np.floor(age))==7 if pd.notna(age) else None),
            okx_calendar_date7=((pd.Timestamp(r.day)-pd.Timestamp(r.launch_utc).tz_localize(None).normalize()).days==7
                                if pd.notna(age) else None),
            model_notional=size,volume_at_launch_face=r.price_contracts*r.launch_face,
            share_pct=pct,within_model_limit=pct<=.1 if np.isfinite(pct) else None))
    result=pd.DataFrame(records).rename(columns={'okx_calendar_day7':'seven_full_days'})
    result.to_csv(HERE/'capacity.csv',index=False,float_format='%.9f')
    print(checked.status.value_counts())
    matched=result[result.status=='observed']
    print(matched[['coin','leg','age_days_at_entry','share_pct']])
    print('matched direct delta',e[e.coin.isin(matched.coin)].direct.sum())
    hist=pd.read_csv(HERE.parent/'guard50/family.csv')
    if len(hist)!=98 or hist.id.duplicated().any() or not hist.p.between(0,1).all():
        raise ValueError('unexpected family')
    ordered=hist.sort_values('p')
    adjusted=(ordered.p*np.arange(98,0,-1)).cummax().clip(upper=1)
    np.testing.assert_allclose(adjusted,ordered.holm98,rtol=0,atol=1e-8)
    print(ordered[ordered.holm98<=.05])


if __name__=='__main__':
    run()
