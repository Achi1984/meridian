"""QT121–125 and QT136–140. Historical model accounting, no orders."""
from contextlib import chdir
from hashlib import sha256
from pathlib import Path
import numpy as np
import pandas as pd
from sa_re import BASE, DIGEST, NAMES, orders, simulate
from stability import path_metrics, read
from study100 import history, factors, PINS


# SA61–65 is on a separate research branch. Keep its exact baseline here.
FEES = {'base': .001, 'stress': .0025}
STATIC = {'RE81_full': 1., 'RE81_half': .5, 'cash': 0.}


def hold(prices, fraction, fee):
    """Allocate once at the common start and sell at the common end."""
    if (len(prices) < 2 or not (0 <= fraction <= 1 and 0 <= fee < 1)
            or not np.isfinite(prices).all() or (prices <= 0).any()):
        raise ValueError('invalid allocation, fee or prices')
    invested = BASE * fraction / (1 + fee)
    marked = invested * (prices / prices.iloc[0])
    sale_fee = marked.iloc[-1] * fee
    curve = BASE * (1 - fraction) + marked
    curve.iloc[-1] -= sale_fee
    return curve, fee * invested + sale_fee


def windows(p):
    # The pinned data ends on the last session in November or December.
    goals = orders(p).RE134
    months = p.index.to_period('M')
    if not months.unique().equals(pd.period_range(months.min(), months.max(), freq='M')):
        raise ValueError('month gap')
    for start in goals.index:
        end = start.to_period('M') + 11
        if end > months[-1]:
            break
        sample = p.loc[start:p.index[months == end][-1]]
        subset = goals.loc[start:sample.index[-1]]
        if len(subset) != 12:
            raise ValueError('missing allocation')
        yield sample, subset


def cases():
    path = Path('daily.csv.gz')
    if sha256(path.read_bytes()).hexdigest() != DIGEST:
        raise ValueError('unexpected TS61 snapshot')
    df = pd.read_csv(path, parse_dates=['date'])
    for (era,cost,lag), raw in df.groupby(['era','cost','lag']):
        prices = raw.set_index('date')[NAMES]
        for sample, targets in windows(prices):
            key = dict(era=era,cost=cost,lag=lag,start=sample.index[0].date(),
                       end=sample.index[-1].date(),calendar=int(sample.index[0].month==1))
            yield key, sample, targets, FEES[cost]


def passive():
    rows = []
    for key, sample, targets, fee in cases():
        active, _ = simulate(sample.RE134,targets,fee)
        allocation = {'RE134':active}
        for name, f in STATIC.items():
            allocation[name] = hold(sample.RE81,f,fee)[0]
        for name, curve in allocation.items():
            key[name] = curve.iloc[-1]
            key[name+'_dd'] = 100*(1-curve/curve.cummax().clip(lower=1000)).max()
        rows.append(key)
    return pd.DataFrame(rows)


def compare(d):
    rows = []
    for (era,cost,lag),group in d.groupby(['era','cost','lag']):
        for name, part in [('rolling',group),('calendar',group[group.calendar==1])]:
            for ctrl in STATIC:
                delta = part.RE134 - part[ctrl]
                rows.append(dict(era=era,cost=cost,lag=lag,window=name,control=ctrl,n=len(part),
                    ahead=int((delta>0).sum()),median_usd=delta.median(),worst_usd=delta.min(),
                    lower_drawdown=int((part.RE134_dd<part[ctrl+'_dd']).sum())))
    return pd.DataFrame(rows)


def discount(q,n):
    q,n = np.asarray(q,float),np.asarray(n,float)
    if (q.shape!=n.shape or q.ndim!=1 or not len(q) or not np.isfinite([q,n]).all()
            or min(q)<0 or max(q)>.25 or min(n)<30 or (n%1!=0).any()):
        raise ValueError('invalid factors')
    return q*n/(n+30)


def paper():
    df = read('walk.csv','91dee9efc0d185101c1b0b9207f16399b4f5f458f4d41e787e573385d885af0a')
    if sha256(Path('../qt61-80/accounts.csv').read_bytes()).hexdigest()!=PINS['../qt61-80/accounts.csv']:
        raise ValueError('changed registry')
    inventory = pd.read_csv('../qt61-80/accounts.csv').set_index('strategy_id',verify_integrity=True)
    records = []
    for key,g in df.groupby('strategy_id'):
        account = inventory.loc[key]
        if len(g)!=account.closed or account.operational or 'M19.183' in key:
            raise ValueError('account')
        known = (g.exit.to_numpy()[:,None] < g.entry.to_numpy()).sum(axis=0)
        if not (known==g.prior).all() or not (g.quarter.notna()==(known>=30)).all():
            raise ValueError('prior exits')
        h = g.dropna(subset=['quarter'])
        if len(h)!=account.eligible:
            raise ValueError('missing trades')
        if h.empty:
            continue
        w = discount(h.quarter,h.prior)
        pl = h.net.to_numpy()
        records.append(dict(strategy_id=key,eligible=len(h),quarter_net=h.quarter.to_numpy()@pl,
            avg_factor=w.mean(),discounted_net=w@pl,matched_net=w.mean()*pl.sum(),
            timing_net=(w-w.mean())@pl))
    return pd.DataFrame(records)


def weekly():
    with chdir('../qt81-100'):
        frames = history()
    rows = []
    for m,frame in frames.items():
        for label in ['net','stress']:
            z = frame[label].to_numpy()
            q = factors(z)
            idx = np.flatnonzero(np.isfinite(q))
            h = discount(q[idx],idx-1)
            for name,w in [('quarter',q[idx]),('discounted',h),('matched',np.full_like(h,h.mean()))]:
                end,dd = path_metrics([w*z[idx]])
                rows.append(dict(model=m,cost=label,method=name,n=len(w),avg_factor=w.mean(),
                                 end_usd=1000*end[0],dd_pct=100*dd[0]))
    return pd.DataFrame(rows)


if __name__=='__main__':
    d = passive()
    for era,g in d.groupby('era'):
        g.to_csv('windows_'+era+'.csv',index=False,float_format='%.10g')
    for name,frame in [('passive',compare(d)),('paper',paper()),('weekly',weekly())]:
        frame.to_csv(name+'.csv',index=False,float_format='%.10g')
