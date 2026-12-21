"""First inverse Exhaustion Short per window, run 50732623169.

Both passive arms expire after one candle. The book arm observes a 1s snapshot
and assumes immediate placement at its best bid. No queue or fill evidence.
"""
from decimal import Decimal, ROUND_FLOOR
import json
import math
from pathlib import Path
import sys
import time

BAR = 900_000
DAY = 96*BAR
DELAY = 1000


def load_case(window):
    c = json.loads(Path(__file__).with_name('book_cases.json').read_text())[window]
    check(c)
    return c


def check(c):
    at = c['at']
    if (type(at) != int or at % BAR or c['previous_at'] != at-BAR
            or len(c['opens']) != 5):
        raise ValueError('timing')
    if not all(math.isfinite(x) and x > 0 for x in
               [c['close'], c['volume'], c['tick'], *c['opens']]):
        raise ValueError('invalid case')
    expected = {str(t) for t in range(at+BAR, at+5*BAR, BAR) if t % (DAY//3) == 0}
    if set(c['funding']) != expected or any(not abs(r)<1 for r in c['funding'].values()):
        raise ValueError('funding gap')


def score(c, entry, maker):
    qty = 1000 / entry
    exit_price = c['opens'][4]
    gross = qty*(exit_price-entry)
    funding = qty*math.fsum(c['opens'][i]*c['funding'].get(str(c['at']+i*BAR), 0)
                            for i in range(1, 5))
    cost = qty*(entry*(.0002 if maker else .0007) + exit_price*.0007)
    return dict(entry=entry, gross=gross, cost=cost, funding=funding,
                net=gross-cost-funding, stress=gross-2*cost-funding)


def proposals(c, snap):
    at = c['at']
    bid, ask = snap['bid'], snap['ask']
    if not at <= snap['book_ms'] <= at+DELAY or not 0 < bid < ask:
        raise ValueError('invalid book')
    totals = []
    for key, best in [('bids',bid), ('asks',ask)]:
        levels = snap[key][:5]
        if len(levels) != 5 or levels[0][0] != best or any(
                not (math.isfinite(x) and x>0) for row in levels for x in row):
            raise ValueError('depth')
        totals.append(math.fsum(q for _,q in levels))
    share = totals[0]/sum(totals)
    spread = 10000*(ask-bid)/((bid+ask)/2)
    tick = Decimal(str(c['tick']))
    limit = float((Decimal(str(c['close']))/tick).to_integral_value(rounding=ROUND_FLOOR)*tick)
    return dict(spread_bps=spread, bid_share=share), {
        'prior': (limit, 'cross' if limit >= ask else 'passive'),
        'smart': (bid, 'passive' if spread <= 10 and share >= .5 else 'filter')}


def compare(c, snap, tape):
    check(c)
    metrics, plans = proposals(c, snap)
    at = c['at']
    items = [dict(at=at, side=1, delay_ms=DELAY, volume=c['volume'], limit=px)
             for px,_ in plans.values()]
    # The archived reader rejects duplicate trade IDs and mismatched volume.
    observed, through = tape(items)
    if observed != {0, 1}:
        raise ValueError('incomplete tape')
    result = {'taker': dict(status='open_model', **score(c, c['opens'][0], False))}
    if not math.isclose(result['taker']['net'], c['control_net'], abs_tol=1e-8):
        raise ValueError('baseline mismatch')
    for idx, (name, (limit, status)) in enumerate(plans.items()):
        if status != 'passive' or idx not in through:
            result[name] = dict(limit=limit, net=0., stress=0.,
                                status='no_through' if status=='passive' else status)
            continue
        row = through[idx]
        if not (at+DELAY < row['through_ms'] < at+BAR and 0 < row['through_price'] < limit):
            raise ValueError('invalid penetration')
        result[name] = dict(status='through_model', through_ms=row['through_ms'],
                            through_price=row['through_price'], **score(c,limit,True))
    return dict(metrics=metrics, book=snap, arms=result)


def main(window):
    import book
    import l2_archive as archive
    book.MARKET = archive.MARKET = 'ALGO-USDT-SWAP'
    c = load_case(window)
    at = c['at']
    target = at + DELAY
    deadline = time.monotonic()+210
    l2 = book._file(4, at//DAY*DAY)
    with archive._stream(l2, deadline) as member:
        rows = archive._book_rows(member, deadline, [target])
        snap = archive._books(rows, [target])[target]
    trades = book._file(1, at)
    with archive._stream(trades, deadline) as member:
        result = compare(c, snap, lambda items: archive._trades(member,deadline,items))
    result.update(window=window, case=c, source=50732623169,
                  archives=[l2['filename'],trades['filename']])
    Path('evidence.json').write_text(json.dumps(result,allow_nan=False))
    print('BOOK', window, at, *[f"{k}={a['status']},{a['net']:.4f},{a['stress']:.4f}"
                               for k,a in result['arms'].items()])


if __name__ == '__main__':
    main(sys.argv[1])
