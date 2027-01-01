"""QT206–210. Independent period summaries, no capital pooling."""
from pathlib import Path
from hashlib import sha256
import pandas as pd
import numpy as np

PINS={
    'history_calendar.csv':'1a4b113bc2e1c4efcd00bee01b492f64b19e6ab2b9e48cdb07fc084f02da4a3f',
    'history_algo.csv':'a1df19bb22c36f36c5ef5d6849927f7157fec1db95a3d40225d4f2ce29f9a768',
    '../qt81-100/weekly.csv':'e2dea55e1810992607d66e41c09aafc93655feb96b731ed3fa24834ae90dd11c',
    '../qt81-100/momentum.csv':'100ef1dff06e6344ac32c8882f5be734cb27af3157afbbaa3551074967c0933d',
}


def read(name):
    if sha256(Path(name).read_bytes()).hexdigest()!=PINS[name]:
        raise ValueError('revised input '+name)
    return pd.read_csv(name)


def calendar(data):
    out=[]
    if len(data)!=36 or not data.calendar.eq(1).all():
        raise ValueError('calendar coverage')
    for (era,cost,lag),g in data.groupby(['era','cost','lag']):
        years=pd.to_datetime(g.start).dt.year
        expected={'early':[2016,2017,2018,2019],'late':[2021,2022,2023,2024,2025]}
        if years.tolist()!=expected[era] or not years.equals(pd.to_datetime(g.end).dt.year):
            raise ValueError('year mismatch')
        diff=g.RE134-g.RE81
        best=diff.idxmax()
        out.append(dict(era=era,cost=cost,lag=lag,n=len(g),ahead=(diff>0).sum(),
            positive=(g.RE134>1000).sum(),lower_dd=(g.RE134_dd<g.RE81_dd).sum(),
            median_delta=diff.median(),mean_delta=diff.mean(),best_year=years[best],
            mean_delta_ex_best=diff.drop(best).mean()))
    return pd.DataFrame(out)


def momentum(weekly,control):
    out=[]
    ctrl=control.set_index(['model','case'],verify_integrity=True)
    for (model,case),g in weekly.groupby(['model','case']):
        dates=pd.to_datetime(g.entry,utc=True)
        if not pd.DatetimeIndex(dates).equals(pd.date_range('2024-01-02',freq='7D',periods=53,tz='UTC')):
            raise ValueError('weekly calendar')
        r=g.return_decimal
        if not np.isfinite(r).all() or r.min()<=-1:
            raise ValueError('weekly returns')
        path=np.r_[1000.,1000*(1+r).cumprod()]
        dd=100*max(1-path/np.maximum.accumulate(path))
        trimmed=1000*(1+r.drop(r.nlargest(5).index)).prod()
        row=ctrl.loc[model,case]
        np.testing.assert_allclose([path[-1],dd,trimmed],
            [row.end_usd,row.dd_pct,row.without_best5],rtol=0,atol=.00001)
        months=(1+r).groupby(dates.dt.strftime('%Y-%m')).prod()
        out.append(dict(model=model,case=case,n=len(r),end_usd=path[-1],dd=dd,
            best_month=months.idxmax(),without_month=path[-1]/months.max(),
            without_week=path[-1]/(1+r.max()),without_top5=trimmed,
            n_positive_months=(months>1).sum(),months=len(months)))
    if len(out)!=4:
        raise ValueError('model coverage')
    return pd.DataFrame(out)


def algo(data):
    out=[]
    for bp,g in data.groupby('bp'):
        all_rows=g[g.arm=='all'].set_index('year',verify_integrity=True)
        up=g[g.arm=='up'].set_index('year',verify_integrity=True)
        if (len(g)!=10 or up.index.tolist()!=list(range(2022,2027))
            or not all_rows.index.equals(up.index) or (up.n>all_rows.n).any()):
            raise ValueError('ALGO coverage')
        out.append(dict(bp=bp,n=len(up),positive=(up.pct>0).sum(),ahead_all=(up.pct>all_rows.pct).sum(),
            ahead_equal=(up.pct>up.matched_pct).sum(),positive_ex_month=(up.without_best_pct>0).sum(),
            positive_ex_trade=(up.without_largest_trade>0).sum(),positive_kelly=(up.kelly_pct>0).sum(),
            idle_kelly=(up.kelly_used==0).sum(),median_pct=up.pct.median(),worst_dd=up.dd.max()))
    return pd.DataFrame(out)


if __name__=='__main__':
    for name,table in [
        ('years',calendar(read('history_calendar.csv'))),
        ('momentum',momentum(read('../qt81-100/weekly.csv'),read('../qt81-100/momentum.csv'))),
        ('filter',algo(read('history_algo.csv')))]:
        table.to_csv('history_'+name+'.csv',index=False,float_format='%.10g')
