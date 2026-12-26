"""MQ03. Pure offline analysis. All timestamps are epoch milliseconds."""
from datetime import datetime
import json
from math import isfinite
from zoneinfo import ZoneInfo

VIENNA = ZoneInfo('Europe/Vienna')
STOP = int(datetime(2027, 1, 1, tzinfo=VIENNA).timestamp()*1000)


def gate(*times):
    if datetime.now(VIENNA).year >= 2027 or any(
        type(t) is not int or not 0 <= t < STOP for t in times
    ):
        raise ValueError('invalid time or locked period')


def positive(*values):
    if not all(isfinite(x) and x > 0 for x in values):
        raise ValueError('invalid price/quantity')


def ahead(row):
    """Visible FIFO quantity in front, unknown if beyond displayed depth."""
    side, price = row['side'], row['limit']
    levels = row['bids' if side == 1 else 'asks']
    if side * (price - levels[-1][0]) < 0:
        return None
    return sum(size for p, size in levels if p == price)


def validate(r):
    at, d, b = r['at'], r['delay_ms'], r['book_ms']
    gate(at, b, at+d, at+900000)
    if type(d) is not int or not 0 <= d < 900000 or b > at+d:
        raise ValueError('invalid arrival')
    side, price = r['side'], r['limit']
    positive(price)
    if side not in (-1, 1) or r['bid'] >= r['ask']:
        raise ValueError('bad side or book')
    for key, sign in [('bid', 1), ('ask', -1)]:
        levels = r[key+'s']
        if not levels or levels[0][0] != r[key]:
            raise ValueError('bad touch')
        for p, q in levels:
            positive(p, q)
        if any(sign*(x[0]-y[0]) <= 0 for x, y in zip(levels, levels[1:])):
            raise ValueError('bad depth order')
    return price >= r['ask'] if side == 1 else price <= r['bid']


def replay(row, qty, trades, mark_ms, exit_price, maker_bp=2, taker_bp=5):
    """Trades are (time_ms, unique_id, aggressor +/-1, price, size).
    Linear instrument, common base units. No cancellation credit.
    exit_price is executable after slippage. Markout includes adverse selection.
    """
    gate(mark_ms)
    cross = validate(row)
    positive(qty, exit_price)
    if not all(isfinite(x) and x >= 0 for x in (maker_bp, taker_bp)):
        raise ValueError('invalid fees')
    arrival = row['at'] + row['delay_ms']
    end = row['at'] + 900000
    if mark_ms < end:
        raise ValueError('mark before expiry')
    queue = ahead(row)
    if not cross and queue is None:
        raise ValueError('unknown queue')
    price, side = row['limit'], row['side']
    filled, previous, seen = 0., -1, set()
    for t, uid, aggressor, p, q in trades:
        gate(t)
        positive(p, q)
        if t < previous or uid in seen or aggressor not in (-1, 1):
            raise ValueError('invalid tape')
        previous = t
        seen.add(uid)
        if cross or not arrival < t < end or aggressor != -side or side*(p-price) > 0:
            continue
        if p != price:  # better priority than a printed through-price
            queue = 0.
        consumed = min(queue, q)
        queue -= consumed
        filled += min(qty-filled, q-consumed)
    gross = filled*side*(exit_price-price)
    fees = filled*(price*maker_bp+exit_price*taker_bp)/10000
    return dict(rejected=cross, filled=filled, unfilled=qty-filled,
                markout=gross, fees=fees, net=gross-fees)


def audit(rows):
    by_delay = {d: {} for d in (100, 250, 500, 1000, 2000, 5000)}
    for r in rows:
        cross = validate(r)
        a, d = r['at'], r['delay_ms']
        expected = 'post_only_cross' if cross else 'passive_trade_through'
        if a in by_delay[d] or r['status'] != expected:
            raise ValueError('duplicate or inconsistent evidence')
        if not cross:
            gate(r['through_ms'])
            positive(r['through_price'])
            if not (a+d < r['through_ms'] < a+900000 and
                    r['side']*(r['through_price']-r['limit']) < 0):
                raise ValueError('invalid through')
        by_delay[d][a] = (r['side'], r['limit'], cross, not cross and ahead(r) is None)
    reference = {t: v[:2] for t,v in by_delay[100].items()}
    if not reference or any({t:v[:2] for t,v in x.items()} != reference for x in by_delay.values()):
        raise ValueError('unpaired')
    return {d: dict(cross=sum(v[2] for v in x.values()),
                    through=sum(not v[2] for v in x.values()),
                    unknown_depth=sum(v[3] for v in x.values())) for d,x in by_delay.items()}


if __name__ == '__main__':
    import sys
    gate()
    with open(sys.argv[1]) as f:
        print(json.dumps(audit(json.load(f)['results']), indent=2))
