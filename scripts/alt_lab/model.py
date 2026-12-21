"""BTC-led offline attribution. Maker fills are strict candle proxies only."""
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR
from itertools import product
from math import isfinite
from statistics import median

from night import factory, check, DAY

ENTRIES = ('taker', 'maker')
EXITS = ('fixed', 'dynamic', 'staged')
FILTERS = ('raw', 'filter')
VARIANTS = tuple('-'.join(v) for v in product(ENTRIES, EXITS, FILTERS))
CUT = 42*96


def passive(previous, bar, side, tick):
    step = Decimal(str(tick))
    units = (Decimal(str(previous))/step).to_integral_value(
        rounding=ROUND_FLOOR if side == 1 else ROUND_CEILING)
    limit = float(step*units)
    # A touching print proves neither queue priority nor a complete fill.
    extreme = bar['low' if side == 1 else 'high']
    if limit > 0 and side*(bar['open']-limit) > 0 and side*(limit-extreme) > 0:
        return limit
    return None


def allowed(btc, bars, i, side):
    last = bars[i-1]
    return (side*(btc[i-1]['close']-btc[i-96]['open']) > 0
            and last['volume'] >= median(b['volume'] for b in bars[i-97:i-1])
            and side*(last['close']-last['open']) > 0)


def legs(bars, i, side, entry, mode):
    """Yield (exit index, price, fraction, intrabar stop)."""
    if mode == 'fixed':
        yield i+4, bars[i+4]['open'], 1., False
        return
    if mode == 'dynamic':
        for j in range(i+2, i+9):
            if j == i+8 or side*(bars[j-1]['close']-bars[j-2]['open']) < 0:
                yield j, bars[j]['open'], 1., False
                return
    # Stage only at an open following a profitable close. Ratchet from
    # closed bars only. If a stop gaps, book the worse open.
    best = None
    for j in range(i+1, i+8):
        close = bars[j-1]['close']
        if best is None:
            if side*(close-entry) < entry*.005:
                continue
            best = close
            yield j, bars[j]['open'], .5, False
        if side*(close-best) > 0:
            best = close
        stop = best*(1-side*.005)
        opening = bars[j]['open']
        extreme = bars[j]['low' if side == 1 else 'high']
        if side*(extreme-stop) <= 0:
            yield j, opening if side*(opening-stop) <= 0 else stop, .5, True
            return
    yield i+8, bars[i+8]['open'], 1. if best is None else .5, False


def compare(btc, bars, rates, tick):
    """Independent paths. Funding precedes exits and entries at each open."""
    start = btc[0]['time']
    check(btc, start)
    check(bars, start)
    if not isfinite(tick) or tick <= 0:
        raise ValueError('tick')
    if not any(set(rates) == set(range(start, start+60*DAY, h*DAY//24))
               for h in (8,4,2,1)) or any(not isfinite(x) or abs(x)>=1 for x in rates.values()):
        raise ValueError('funding')
    free, rows = {}, []
    for i in range(100, len(bars)-4):
        boundary = CUT if i < CUT else len(bars)
        if i+4 >= boundary:
            continue
        for idea, side in factory(btc, bars, i):
            eligible = allowed(btc, bars, i, side)
            for style in ENTRIES:
                entry = (bars[i]['open'] if style == 'taker' else
                         passive(bars[i-1]['close'], bars[i], side, tick))
                if entry is None:
                    continue
                qty = 1000/entry
                for mode in EXITS:
                    # Reserve full horizon even if a faster exit is possible.
                    if mode != 'fixed' and i+8 >= boundary:
                        continue
                    gross = funding = cost = 0.
                    for end, price, fraction, within in legs(bars, i, side, entry, mode):
                        size = qty*fraction
                        gross += side*size*(price-entry)
                        funding += side*size*sum(b['open']*rates.get(b['time'],0)
                                                 for b in bars[i+1:end+1])
                        cost += (size*(entry+price)*.0007 if style == 'taker' else
                                 size*(entry*.0002 + price*.0007))
                    net = gross-cost-funding
                    for gate in FILTERS:
                        if gate == 'filter' and not eligible:
                            continue
                        variant = '-'.join((style, mode, gate))
                        key = idea, variant
                        if i < free.get(key, 0):
                            continue
                        free[key] = end + int(within)
                        rows.append(dict(idea=idea, variant=variant, i=i, end=end,
                                         net=net, stress=net-cost, window='early' if i<CUT else 'late',
                                         side=side, time=bars[i]['time'], gross=gross,
                                         funding=funding, cost=cost, entry=entry))
    return rows
