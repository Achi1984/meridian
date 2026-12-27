"""ECO30 independent audit of one synthetic books stream on 2000-01-01 UTC.

Reconstruct the last quantity per side and price from the raw payloads.
A broken stream requires a new call starting with a full snapshot.
Totals cover only supplied levels. No trade or exchange connection.
"""
from decimal import Decimal, localcontext
import json
import re

DAY = 946684800000


def demand(ok, reason):
    if not ok:
        raise ValueError(reason)


def unique(pairs):
    result = dict(pairs)
    demand(len(pairs) == len(result), 'duplicate JSON key')
    return result


def amount(text):
    demand(type(text) is str and re.fullmatch(r'[0-9]{1,24}(?:\.[0-9]{1,24})?', text),
           'expected unsigned decimal')
    return Decimal(text)


def verify(frames):
    demand(isinstance(frames, (list, tuple)) and frames, 'missing snapshot')
    try:
        with localcontext() as ctx:
            ctx.prec = 64
            return reconstruct(frames)
    except (TypeError, KeyError, AttributeError, IndexError) as err:
        raise ValueError('malformed frame') from err


def reconstruct(frames):
    market = frames[0]['instrument']
    demand(market in ('ALGO-USDT-SWAP', 'WLD-USDT-SWAP'), 'wrong instrument')
    levels = {}
    audit = []
    seq, exchange, receipt = -1, DAY, DAY
    for i, frame in enumerate(frames):
        demand(type(frame['raw']) is str, 'text required')
        packet = json.loads(frame['raw'], object_pairs_hook=unique)
        arg = packet['arg']
        demand(arg['channel'] == 'books' and arg['instId'] == market == frame['instrument'],
               'stream mismatch')
        demand(packet['action'] == ('update' if i else 'snapshot'), 'unexpected action')
        demand(type(packet['data']) is list and len(packet['data']) == 1, 'data count')
        event = packet['data'][0]
        demand(type(event['ts']) is str and re.fullmatch('[0-9]{12}', event['ts']),
               'timestamp')
        when, received = int(event['ts']), frame['received']
        demand(type(received) is int and exchange <= when <= received < DAY + 86400000
               and receipt <= received, 'time order')
        exchange, receipt = when, received
        new, prev = event['seqId'], event['prevSeqId']
        demand(type(new) is type(prev) is int and prev == seq and new >= 0,
               'sequence chain')
        demand(new > seq or (new == seq and event['bids'] == event['asks'] == []),
               'sequence replay or reset')
        seq = new
        edits = {}
        for side in ('bids', 'asks'):
            demand(type(event[side]) is list, 'levels')
            for row in event[side]:
                demand(type(row) is list and len(row) == 4 and row[2] == '0'
                       and type(row[3]) is str and re.fullmatch('[0-9]+', row[3]), 'row')
                price, qty = map(amount, row[:2])
                key = (side, price)
                demand(price > 0 and key not in edits and (i or qty > 0), 'invalid level')
                edits[key] = qty
        levels.update(edits)
        levels = {k: v for k, v in levels.items() if v}
        bids, asks = ({p: n for (s, p), n in levels.items() if s == side}
                      for side in ('bids', 'asks'))
        demand(bids and asks and max(bids) < min(asks), 'empty or crossed book')
        audit.append((max(bids), min(asks), sum(bids.values()), sum(asks.values())))
    return audit
