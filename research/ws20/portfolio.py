"""WS01–05,10,20. Run from repository root. No live account interfaces."""
from random import Random
import numpy as np
import pandas as pd
from scripts.v12 import allocation as ls
from research.ws20 import macro


def validate(panel):
    macro._index(panel.index)
    if (not panel.columns.is_unique or panel.shape[1] < 2 or
            not all(isinstance(s, str) and s.strip() for s in panel.columns) or
            not (panel.index.to_series().diff().dropna() == macro.DAY).all() or
            not np.isfinite(panel.values).all() or (panel <= -1).any().any()):
        raise ValueError("complete daily net curves with positive NAV required")


def correlations(panel):
    validate(panel)
    return panel.tail(60).corr()  # NaN for flat bots


def budget(history):
    from skfolio import RiskMeasure
    from skfolio.exceptions import ConvexOptimizationError
    from skfolio.optimization import RiskBudgeting
    if (history.std() == 0).any():
        return np.zeros(history.shape[1]), "constant"
    try:
        fit = RiskBudgeting(risk_measure=RiskMeasure.CVAR, cvar_beta=.95).fit(history)
    except (ConvexOptimizationError, ValueError, RuntimeError) as exc:
        return np.zeros(history.shape[1]), type(exc).__name__
    w = np.asarray(fit.weights_)
    if not np.isfinite(w).all() or w.min() < -1e-6 or abs(w.sum()-1) > 1e-5:
        raise ValueError("invalid skfolio fit")
    w = w.clip(0)
    w /= w.sum()
    loss = ls._es(history.values @ w, 5)
    return w * (.01 / max(.01, loss)), "ok"


def targets(panel):
    validate(panel)
    rng = Random(12025)
    equal = np.ones(panel.shape[1]) / panel.shape[1]
    out = {k: panel * 0. for k in ("Equal", "LS23", "LS24", "LS25", "WS03")}
    status = pd.Series("warmup", index=panel.index)
    for i in range(ls.WARMUP, len(panel)):
        hist = panel.iloc[max(0, i-ls.WINDOW):i]
        series = hist.values.T.tolist()
        eligible = [j for j, s in enumerate(series) if np.count_nonzero(s) >= ls.MIN_ACTIVE]
        out["Equal"].iloc[i] = equal
        es = ls._es([ls._dot(equal, row) for row in hist.values], 5)
        out["LS23"].iloc[i] = equal * (.01 / max(.01, es))
        raw = np.array([ls._kelly(s) if j in eligible else 0 for j,s in enumerate(series)])
        out["LS24"].iloc[i] = raw / max(1., raw.sum())
        out["LS25"].iloc[i] = ls._thompson(series, eligible, rng)
        out["WS03"].iloc[i], status.iloc[i] = budget(hist)
    return out, status


def step(weights, target, returns, fee):
    delta = np.clip(target - weights, -.25, .25)
    sells, buys = (-delta).clip(0), delta.clip(0)
    funds = max(0., 1 - weights.sum() + sells.sum() * (1-fee))
    if buys.sum():
        buys *= min(1., funds / ((1+fee)*buys.sum()))
    trade = buys - sells
    cost = fee * abs(trade).sum()
    held = weights + trade
    net = held @ returns - cost
    if net <= -1 or held.sum() + cost > 1+1e-10:
        raise ArithmeticError("insolvent")
    return net, held * (1 + returns) / (1 + net), trade


def simulate(panel, goals, bp):
    validate(panel)
    if (bp not in (10,20) or not goals.index.equals(panel.index) or
            not goals.columns.equals(panel.columns) or not np.isfinite(goals.values).all()
            or (goals < 0).any().any() or (goals.sum(axis=1)>1+1e-9).any()):
        raise ValueError("invalid targets")
    w = np.zeros(panel.shape[1])
    daily, trades = [], []
    for r, goal in zip(panel.values, goals.values):
        ret, w, trade = step(w, goal, r, bp/10000)
        daily.append(ret)
        trades.append(trade)
    return pd.Series(daily,index=panel.index), pd.DataFrame(trades,index=panel.index,columns=panel.columns)


def verify_bt(panel, trades, daily, bp):
    """WS20 replay actual signed notionals via a separate fractional-share ledger."""
    import bt
    validate(panel)
    index = panel.index.tz_localize(None)
    prices = (1+panel.reset_index(drop=True)).cumprod()*100
    prices.index = index
    prices.loc[index[0]-macro.DAY] = 100.
    prices = prices.sort_index()
    class Replay(bt.Algo):
        def __call__(self, target):
            i = prices.index.get_loc(target.now)
            if i < len(panel):
                amount = trades.iloc[i] * target.value
                for name, usd in amount.sort_values().items():
                    if usd:
                        target.transact(usd / prices.iloc[i][name], child=name)
            return True
    b = bt.Backtest(bt.Strategy("ws", [Replay()]), prices, initial_capital=1000.,
                    integer_positions=False, commissions=lambda q,p: abs(q*p)*bp/10000,
                    progress_bar=False)
    b.run()
    # bt marks after each rebalance. Compare before the following day's transfer.
    expected = 1000*(1+daily).cumprod()
    expected *= 1-trades.abs().sum(axis=1).shift(-1,fill_value=0)*bp/10000
    np.testing.assert_allclose(b.strategy.values.reindex(index), expected, atol=1e-6, rtol=1e-9)


def metrics(r):
    weeks = (1+r).groupby(r.index.strftime("%G-%V")).prod()-1
    stress = weeks.drop(weeks.nlargest(5).index) if len(weeks)>5 else None
    return dict(n=len(r), net=(1+r).prod()-1, drawdown=ls._drawdown(r),
                ex5weeks=None if stress is None else (1+stress).prod()-1)


def compare(panel, vintages=None):
    panel = panel.sort_index(axis=1)
    goals, status = targets(panel)
    score = None
    if vintages is not None:
        score = macro.scores(vintages, panel.index).score
        scale = macro.exposure(score)
        goals.update({k+"_macro": v.mul(scale,axis=0) for k,v in goals.items()})
    rows, paths = [], {}
    for name, goal in goals.items():
        for bp in (10,20):
            r, trades = simulate(panel,goal,bp)
            verify_bt(panel,trades,r,bp)
            paths[name,bp] = r
            groups = {"all":r, **{str(y):g for y,g in r.groupby(r.index.year)}}
            if score is not None:
                groups.update({k:r[mask] for k,mask in [("negative",score<0),("other",score>=0)] if mask.any()})
            for group, series in groups.items():
                rows.append(dict(policy=name,bp=bp,group=group,**metrics(series)))
    return pd.DataFrame(rows), pd.DataFrame(paths), status
