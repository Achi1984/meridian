"""Linear paper scenarios only. No account access, reservations or order client."""
from decimal import Decimal
from fractions import Fraction as F

from risk import allow


def number(v):
    if type(v) not in (int, float, Decimal):
        raise ValueError
    return F(str(v))


def preview(account, plan):
    """Report veto or model size. No execution permission, even on success."""
    result = dict(execution=False, status='blocked')

    def blocked(reason):
        return dict(result, reason=reason)

    try:
        if account['stopped'] is not False:
            return blocked('stop')
        equity, peak, day = (number(account[k]) for k in ('equity', 'peak', 'day_start'))
        if min(equity, day) <= 0 or peak < max(equity, day):
            return blocked('invalid_equity')
        if equity * 100 <= peak * 90:
            return blocked('drawdown')
        if equity * 100 <= day * 98:
            return blocked('daily_loss')
        now, quote, beat = (plan[k] for k in ('now_ms', 'quote_ms', 'heartbeat_ms'))
        if any(type(x) is not int or x <= 0 for x in (now, quote, beat)):
            return blocked('invalid_clock')
        if not 0 <= now-beat < 7200000:
            return blocked('heartbeat')
        if not 0 <= now-quote < 5000:
            return blocked('quote_age')
        bid, ask, normal, stop, step, fee, gap, typical, minimum = (
            number(plan[k]) for k in ('bid', 'ask', 'normal_spread', 'stop', 'step',
                                      'cost_bp_per_side', 'gap_per_unit', 'normal_qty', 'min_notional'))
        if min(bid, normal, stop, step, typical, minimum) <= 0 or bid >= ask or fee < 0 or gap < 0:
            return blocked('invalid_market')
        if ask-bid >= 5*normal:
            return blocked('spread')
        if plan['side'] == 'long' and stop < bid:
            entry = ask
        elif plan['side'] == 'short' and stop > ask:
            entry = bid
        else:
            return blocked('invalid_stop')
        budget = equity / (400 if equity*100 <= peak*95 else 200)
        loss = abs(entry-stop) + gap + (entry+stop)*fee/10000
        # Both the risk cap and the unlevered notional cap include costs.
        cash = entry*(1+fee/10000)
        lots = min(budget // (loss*step), equity // (cash*step))
        qty = lots * step
        if not lots or qty*entry < minimum:
            return blocked('below_minimum')
        if qty >= 3*typical:
            return blocked('oversize')
        # V12 accepts decimal amounts. Round risk up to the nearest 1e-8.
        risk = Decimal(-(-qty*loss*100000000 // 1)).scaleb(-8)
        if number(risk) < qty*loss or number(risk) > budget:
            return blocked('precision')
        ok, reason = allow(account, dict(action='entry', group=plan['group'], risk=risk))
        if not ok:
            return blocked(reason)
        return dict(status='model_only', execution=False, quantity=str(qty),
                    planned_risk=str(risk), budget=str(budget))
    except (TypeError, ValueError, KeyError, ArithmeticError):
        return blocked('missing_or_invalid')
