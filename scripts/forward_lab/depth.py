"""V12.46: first late taker-fixed-raw lag per asset in run 50732623169.

Trade-through is evidence of a print, never confirmation of our fill.
Entry-bar volume checks the tape after the decision; it is not a signal.
"""
import json
import math
import sys
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR
from pathlib import Path

BAR = 900000
DAY = BAR * 96
DELAYS = (100, 1000, 2000)


def load_case(coin):
    if coin not in ('ETH', 'SOL'):
        raise ValueError('unsupported symbol')
    return json.loads(Path(__file__).with_name('depth_cases.json').read_text())[coin]


def orders(case):
    at = case['at']
    if (type(at) is not int or at % BAR or type(case['previous_at']) is not int
            or case['previous_at'] != at - BAR or case['signal_side'] not in (-1, 1)):
        raise ValueError('case timing or side')
    for name in ('tick', 'volume', 'close'):
        x = case[name]
        if type(x) not in (float, int) or not math.isfinite(x) or x <= 0:
            raise ValueError(name)
    tick, close = Decimal(str(case['tick'])), Decimal(str(case['close']))
    requests = []
    for side in (case['signal_side'], -case['signal_side']):
        rounding = ROUND_FLOOR if side == 1 else ROUND_CEILING
        price = tick * (close / tick).to_integral_value(rounding=rounding)
        if price <= 0:
            raise ValueError('invalid limit')
        requests.extend(dict(at=at, side=side, limit=float(price), delay_ms=delay,
                             volume=case['volume']) for delay in DELAYS)
    return requests


def validate(requests, results):
    if len(requests) != len(results):
        raise ValueError('incomplete report')
    for q, r in zip(requests, results):
        if any(q[k] != r.get(k) for k in q):
            raise ValueError('request mismatch')
        if r['status'] == 'unavailable':
            continue
        arrival = q['at'] + q['delay_ms']
        if not arrival - 1000 <= r['book_ms'] <= arrival or not 0 < r['bid'] < r['ask']:
            raise ValueError('invalid book')
        side, price = q['side'], q['limit']
        crossed = price >= r['ask'] if side == 1 else price <= r['bid']
        if crossed != (r['status'] == 'post_only_cross'):
            raise ValueError('cross mismatch')
        if r['status'] == 'passive_trade_through':
            if not (arrival < r['through_ms'] < q['at'] + BAR
                    and side * (r['through_price'] - price) < 0):
                raise ValueError('invalid trade-through')
        elif r['status'] not in ('passive_no_through_observed', 'post_only_cross'):
            raise ValueError('unknown status')


def main(coin):
    import book
    import l2_archive as archive
    case = load_case(coin)
    # This CLI handles exactly one instrument in a dedicated Python process.
    book.MARKET = archive.MARKET = coin + '-USDT-SWAP'
    archive._file = book._file
    requests = orders(case)
    report = archive.check_day(case['at'] // DAY * DAY, requests)
    validate(requests, report['results'])
    report.update(coin=coin, case=case, source_run=50732623169)
    for r in report['results']:
        orientation = 'original' if r['side'] == case['signal_side'] else 'inverse'
        print('BOOK', coin, r['at'], orientation, r['side'], r['delay_ms'],
              r['status'], r.get('reason', '-'))
    Path('evidence.json').write_text(json.dumps(report, allow_nan=False))


if __name__ == '__main__':
    main(sys.argv[1])
