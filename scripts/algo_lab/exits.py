"""One-hour ALGO long exits. All simulated stops start after the entry bar."""
from math import fsum, isfinite


def _atr(bars, j):
    """Mean true range of 14 bars closed before j opens."""
    if j < 15:
        raise ValueError('ATR requires 14 closed bars and their previous close')
    return fsum(max(bars[k]['high'], bars[k-1]['close'])
                - min(bars[k]['low'], bars[k-1]['close'])
                for k in range(j-14, j)) / 14


def simulate(bars, rates, i, mode, entry=None):
    """Settle funding at the open before any exit. Stress holds the path fixed."""
    if mode not in ('fixed', 'be', 'atr') or i < 0 or i+4 >= len(bars):
        raise ValueError('invalid mode or horizon')
    fee = .0007 if entry is None else .0002
    price = bars[i]['open'] if entry is None else entry
    if not isfinite(price) or price <= 0:
        raise ValueError('invalid entry')
    qty = 1000 / price
    funded = 0.
    stop = None
    reason = 'timeout'
    for j in range(i+1, i+5):
        bar = bars[j]
        opening = bar['open']
        funded += opening * rates.get(bar['time'], 0.)
        exit_price = opening
        if j == i+4:
            break
        last = bars[j-1]['close']
        if mode == 'fixed' or (stop is None and last-price < .005*price):
            continue
        if mode == 'be':
            # Solve exit*(1-fee_exit) = entry*(1+fee_entry) + funding.
            target = (price*(1+fee)+funded)/(1-.0007)
        else:
            target = last-1.5*_atr(bars, j)
        stop = target if stop is None else max(stop, target)
        if bar['low'] <= stop:
            reason = mode
            exit_price = min(opening, stop)
            break
    gross = qty*(exit_price-price)
    cost = qty*(fee*price+.0007*exit_price)
    funding = qty*funded
    net = gross-cost-funding
    return dict(net=net, stress=net-cost, cost=cost, funding=funding,
                end=j, reason=reason, gross=gross, price=exit_price)
