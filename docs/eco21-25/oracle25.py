"""ECO25. Offline oracle for synthetic, contiguous full-book snapshots only.

All values use integer tick-lots. Funding is a signed credit. Each leg
is an independent liquidity probe. Any shortfall invalidates net P&L.
The 500 ms freshness limit is a synthetic fixture from ECO12.
"""
from bisect import bisect_left, bisect_right
from fractions import Fraction
from itertools import accumulate, pairwise

DAY = 946684800000

def demand(ok, reason):
    if not ok:
        raise ValueError(reason)

def instant(t):
    demand(type(t) is int and DAY <= t < DAY + 172800000, 'outside synthetic window')
    return t

def positive(v):
    return type(v) is int and v > 0

def leg(data, direction, size, symbol):
    choice = instant(data['decision'])
    arrival = instant(data['arrival'])
    demand(choice < arrival, 'arrival order')
    tape = data['books']
    demand(isinstance(tape, (list, tuple)) and len(tape) >= 2, 'missing books')
    for b in tape:
        demand(b.get('symbol', symbol) == symbol and positive(b['seq']), 'identity')
        demand(instant(b['exchange']) <= instant(b['received']), 'negative transport')
        for field, sign in [('asks', 1), ('bids', -1)]:
            levels = b[field]
            demand(isinstance(levels, (tuple, list)) and levels, 'empty book')
            for row in levels:
                demand(isinstance(row, (tuple, list)) and len(row) == 2 and
                       all(map(positive, row)), 'bad level')
            demand(all(sign * (y[0]-x[0]) > 0 for x,y in pairwise(levels)), 'level order')
        demand(b['bids'][0][0] < b['asks'][0][0], 'crossed')
    for a,b in pairwise(tape):
        demand(a['seq'] + 1 == b['seq'] and a['exchange'] <= b['exchange']
               and a['received'] <= b['received'], 'discontinuity')
    times = [b['exchange'] for b in tape]
    observed = bisect_right([b['received'] for b in tape], choice)
    cut = bisect_left(times, arrival)
    demand(observed and cut < len(tape) and times[cut] > arrival, 'unbounded or ambiguous')
    demand(choice-times[observed-1] <= 500 and arrival-times[cut-1] <= 500, 'stale')
    selected = tape[cut-1]['asks' if direction == 1 else 'bids']
    ends = list(accumulate((n for _,n in selected), initial=0))
    amount = sum(p*(min(size, hi)-min(size, lo))
                 for (p,_),(lo,hi) in zip(selected, pairwise(ends)))
    return amount, ends[-1] >= size, tape[observed-1]['seq']

def verify(case):
    try:
        symbol, side, qty = case['symbol'], case['side'], case['qty']
        fee, flow = case['fee_bp'], case['funding']
        demand(symbol in ('TEST_ALGO', 'TEST_WLD'), 'synthetic only')
        demand(type(side) is int and abs(side) == 1 and positive(qty), 'side or size')
        demand(type(fee) is int and 0 <= fee <= 10000 and type(flow) is int, 'costs')
        x, full_x, known_x = leg(case['entry'], side, qty, symbol)
        y, full_y, known_y = leg(case['exit'], -side, qty, symbol)
        demand(case['entry']['arrival'] <= case['exit']['decision'], 'overlapping legs')
        cash = side*(y-x) + flow - Fraction((x+y)*fee, 10000)
        return dict(entry_value=x, exit_value=y, net=cash if full_x and full_y else None,
                    entry_known=known_x, exit_known=known_y)
    except (TypeError, KeyError, AttributeError, IndexError) as err:
        raise ValueError('malformed fixture') from err
