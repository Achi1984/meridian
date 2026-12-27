"""RE90 supplementary diagnostic. Same risk review dates for all strategies."""
import numpy as np
import pandas as pd
import portfolio as p


def overlay(c,o,r,dates,raw,lag):
    # Maintain a virtual unscaled basket between original target dates.
    # Update its composition for price drift using only prices known at month end.
    starts = np.flatnonzero(~dates.to_period('M').duplicated())
    returns = c.pct_change(fill_method=None).values
    out = {}
    multiplier = 1.
    for t in starts:
        i = c.index.get_loc(dates[t])-1
        if t in raw:
            target = raw[t]
            entry = c.index.get_loc(dates[t])+lag-1
            base = target/o.iloc[entry].values
            cash = max(0.,1-target.sum())
            w = target
        else:
            for j in range(entry+1,i+1):
                cash += p.old.interest(cash,r.iloc[j],(c.index[j]-c.index[j-1]).days)
            entry = i
            value = base*c.iloc[i].values
            w = value/(cash+value.sum())
        vol = np.std(returns[i-251:i+1]@w,ddof=1)*np.sqrt(252)
        scale = min(1.,.10/vol)
        # Keep the original holding schedule unless the overlay is binding or released.
        if t in raw or scale<1. or multiplier<1.:
            out[t] = w*scale
        multiplier = scale
    return out


def run():
    c,o,r,_ = p.load()
    rows = []
    for era,(start,end) in p.ERAS.items():
        dates = c.loc[start:end].index
        schedules = p.plans(c,dates)
        d = dates,o.loc[dates].values,c.loc[dates].values,r.loc[dates].values
        for model in p.MODELS:
            for lag in (1,2):
                plan = overlay(c,o,r,dates,schedules[model,'raw'],lag)
                for cost in ('base','stress'):
                    x,fees,n = p.simulate(d,plan,cost,lag)
                    rows.append((era,cost,lag,model,*p.metric(x),fees,n))
    df = pd.DataFrame(rows,columns='era cost lag model net cagr dd calmar vol no5 fees orders'.split())
    assert len(df)==64 and not df.isna().any().any()
    df.to_csv('common.csv',index=False,float_format='%.8f')
    print(df.groupby('model').agg(dict(calmar='min',cagr='min',vol='max',dd='max')).sort_values('calmar',ascending=False))


if __name__=='__main__':
    run()
