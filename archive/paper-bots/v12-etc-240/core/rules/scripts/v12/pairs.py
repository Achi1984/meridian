"""LS21/22 isolated 15m research. No order routing or state outside this module.

Daily estimators see only earlier UTC days. LS21 trades deviations of BTC
log price with and without a two-OU-half-life timeout. LS22 models log BTC
against log ETH, with an approximate Engle-Granger screen. DF regressions
use zero augmentation lags, fixed conservative screening thresholds and
no p-value claims. Short samples and repeated selection limit inference.
"""
from collections import Counter
from math import ceil, log, sqrt
from statistics import fmean

from risk import allow
from sweep import BAR, DAY, _check, _number


def _df(values, constant=True):
    """OLS lag coefficient and t statistic against unit root."""
    x, y = values[:-1], values[1:]
    mx, my = (fmean(x), fmean(y)) if constant else (0., 0.)
    xx = sum((v-mx)**2 for v in x)
    if xx < 1e-18:
        return None
    phi = sum((a-mx)*(b-my) for a,b in zip(x,y)) / xx
    rss = sum((b-my-phi*(a-mx))**2 for a,b in zip(x,y))
    if rss < 1e-18:
        return None
    return phi, (phi-1)*sqrt(xx*(len(x)-1-int(constant))/rss)


def _integrated(values):
    level = _df(values)
    diff = _df([b-a for a,b in zip(values, values[1:])])
    return bool(level and diff and level[1] > -2.9 and diff[1] < -3.0)


def _fit(y, x=None):
    """Fixed window, never include the signal close in its own fit."""
    beta = 0.
    if x is not None:
        if not (_integrated(x) and _integrated(y)):
            return None
        mx, my = fmean(x), fmean(y)
        beta = sum((a-mx)*(b-my) for a,b in zip(x,y))/sum((a-mx)**2 for a in x)
        if not .1 <= beta <= 5:
            return None
        y = [b-beta*a for a,b in zip(x,y)]
    center = fmean(y)
    residual = [v-center for v in y]
    stats = _df(residual, constant=x is None)
    if not stats or stats[1] > (-3.5 if x is not None else -3.0):
        return None
    phi, tstat = stats
    if not 0 < phi < 1:
        return None
    half = -log(2)/log(phi)
    sigma = sqrt(fmean(r*r for r in residual))
    if sigma < 1e-8 or not 1 <= half <= 48:
        return None
    return dict(beta=beta, center=center, sigma=sigma, half_bars=half, df=tstat)


def _z(model, values):
    spread = values[0] - (model['beta']*values[1] if len(values)==2 else 0)
    return (spread-model['center'])/model['sigma']


def _validate(bars, costs, factor):
    _check(bars)
    if not bars or bars[0]['time']%DAY or len(bars)%96:
        raise ValueError('full UTC days required')
    start, end = bars[0]['time'], bars[-1]['time']+BAR
    rates = costs['funding']
    if (not isinstance(rates, dict) or
            not any(set(rates)==set(range(start,end,h*4*BAR)) for h in (8,4,2,1)) or
            any(not _number(r) or abs(r)>=1 for r in rates.values())):
        raise ValueError('incomplete or invalid funding')
    fee, slip = costs.get('fee_bps',5), costs.get('slip_bps',2)
    if any(not _number(v) or not 0 <= v*factor < 10000 for v in (fee,slip)):
        raise ValueError('invalid costs')
    return fee*factor/10000, slip*factor/10000, rates


def _liquidate(legs, prices):
    pnl = fees = 0.
    for (q, entry, fee, slip), px in zip(legs,prices):
        fill = px*(1-slip if q>0 else 1+slip)
        pnl += q*(fill-entry)
        fees += abs(q)*fill*fee
    return pnl-fees, fees


def _simulate(series, rules, stopped, timeout):
    pair = len(series)==2
    logs = [[log(b['close']) for b in bars] for bars in series]
    window = 384 if pair else 192
    cash = peak = mark = day = week = 1000.
    drawdown = 0.
    model = trade = pending = exit_reason = None
    trades, daily = [], []
    counts = Counter()
    for i, candles in enumerate(zip(*series)):
        t = candles[0]['time']
        opens = [b['open'] for b in candles]
        if t%DAY == 0:
            day = mark
            if (t//DAY+3)%7 == 0:
                week = mark
            if i>=window:
                counts['fit_days'] += 1
                model = _fit(*(v[i-window:i] for v in logs))
                counts['accepted_days'] += int(model is not None)
        if trade:
            paid = sum(leg[0]*px*rule[2].get(t,0.)
                       for leg,px,rule in zip(legs,opens,rules))
            cash -= paid
            trade['funding'] += paid
        if pending:
            side, fitted, z = pending
            pending = None
            beta = fitted['beta']
            # Normalize gross notional to one. Each leg has a 2% stop.
            weights = [side/(1+beta), -side*beta/(1+beta)]
            unit = [(w/o, o*(1+slip if w>0 else 1-slip), fee, slip)
                    for w,o,(fee,slip,_) in zip(weights,opens,rules)]
            stops = [o*(.98 if q>0 else 1.02) for (q,*_),o in zip(unit,opens)]
            entry_fee = sum(abs(q)*entry*fee for q,entry,fee,_ in unit)
            loss = entry_fee-_liquidate(unit,stops)[0]
            gross = min(cash*.00499999/loss, cash/(1+entry_fee))
            state = dict(equity=cash, day_start=day, week_start=week, peak=peak,
                         open_risk=0., group_risk={'crypto':0.}, stopped=stopped)
            ok, reason = allow(state,dict(action='entry', group='crypto', risk=gross*loss))
            if ok:
                before = cash
                legs = [(q*gross,entry,fee,slip) for q,entry,fee,slip in unit]
                trade = dict(entry_time=t, signal_time=t-BAR, side=side, z=z,
                             model=fitted, quantities=[leg[0] for leg in legs],
                             fees=entry_fee*gross, funding=0., risk=gross*loss)
                cash -= trade['fees']
            else:
                counts[reason] += 1
        mark = cash
        if trade:
            if exit_reason:
                prices = opens
            else:
                # Unknown intrabar sequencing. On either stop charge both
                # legs their adverse extreme up to the stop, plus open gaps.
                prices = []
                for (q,*_), b, stop in zip(legs,candles,stops):
                    sign = 1 if q>0 else -1
                    worst = b['low'] if q>0 else b['high']
                    if sign*(worst-stop)<=0:
                        exit_reason = 'stop'
                        worst = sign*min(sign*stop, sign*b['open'])
                    prices.append(worst)
            if exit_reason:
                pnl, fees = _liquidate(legs,prices)
                cash += pnl
                mark = cash
                trade['fees'] += fees
                trade.update(exit_time=t+BAR if exit_reason=='stop' else t,
                             reason=exit_reason, net=cash-before)
                trades.append(trade)
                trade = exit_reason = None
            else:
                mark += _liquidate(legs,[b['close'] for b in candles])[0]
                z = _z(fitted,[v[i] for v in logs])
                age = (t-trade['entry_time'])//BAR+1
                if side*z >= -.5:
                    exit_reason = 'reversion'
                elif side*z <= -4:
                    exit_reason = 'divergence'
                elif timeout and age>=ceil(2*fitted['half_bars']):
                    exit_reason = 'ou_timeout'
                elif age>=96:
                    exit_reason = 'max_age'
        elif model:
            z = _z(model,[v[i] for v in logs])
            if 2 <= abs(z) < 4:
                pending = (-1 if z>0 else 1), model, z
        peak = max(peak,mark)
        drawdown = max(drawdown,1-mark/peak)
        if mark<=0:
            raise ValueError('nonpositive equity')
        if (t+BAR)%DAY == 0:
            daily.append(mark/day-1)
    return dict(variant='LS22' if pair else 'LS21', equity=mark, drawdown=drawdown,
                trades=trades, daily=daily, open=int(bool(trade)), diagnostics=dict(counts))


def run(bars, other, costs, other_costs, factor=1):
    if factor not in (1,2):
        raise ValueError('invalid stress factor')
    btc = _validate(bars,costs,factor)
    stopped = costs.get('stopped',False)
    timed = _simulate([bars],[btc],stopped,True)
    base = _simulate([bars],[btc],stopped,False)
    timed['diagnostics']['control'] = dict(equity=base['equity'],drawdown=base['drawdown'],
                                            closed=len(base['trades']),open=base['open'])
    result = {'LS21':timed}
    if other is not None:
        eth = _validate(other,other_costs,factor)
        if len(other)!=len(bars) or other[0]['time']!=bars[0]['time']:
            raise ValueError('misaligned histories')
        result['LS22'] = _simulate([bars,other],[btc,eth],
                                   stopped or other_costs.get('stopped',False),False)
    return result
