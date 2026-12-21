"""One offline V12.103 opportunity. Never fetch data or update a ledger."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from maker134.study import shadow, MAX_INPUT, unique
from engine108 import advance, MAKER


def digest(obj):
    raw = json.dumps(obj, sort_keys=True, separators=(',', ':'), allow_nan=False)
    return hashlib.sha256(raw.encode()).hexdigest()


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


class Replay:
    """Only recorded, exactly keyed receipts. No fallback to a live feed."""
    def __init__(self, source):
        self.source = source

    def now(self):
        return self.source['end']

    def contract(self, coin):
        c = self.source['contracts'][coin]
        require(c['instId'] == coin+'-USDT-SWAP', 'wrong contract')
        return c

    def tick(self, coin):
        return self.contract(coin)['tick']

    def lot(self, coin):
        return self.contract(coin)['lot']

    def minimum(self, coin):
        return self.contract(coin)['minimum']

    def book(self, coin):
        b = self.source['books'][coin]
        c = self.contract(coin)
        require((b['instId'], b['ctVal']) == (c['instId'], c['ctVal']), 'wrong book')
        return b

    def rows(self, name, coin, start, end):
        r = self.source[name][coin]
        require(r['complete'] is True and r['instId'] == coin+'-USDT-SWAP'
                and (r['start_ms'], r['end_ms']) == (start, end), 'settlement gap')
        return r['rows']

    def trades(self, coin, start, end):
        return self.rows('trades', coin, start, end)

    def funding(self, coin, start, end):
        return self.rows('funding', coin, start, end)


def capture(bundle, pin, seen=()):
    result = dict(status='unmatched', packet=None)
    try:
        src = bundle['decision']
        require(src.get('origin') == 'original' and digest(src) == pin, 'unmatched decision')
        event = src['event']
        coin, end = event['coin'], src['end']
        key = digest(['V12.103', coin, end])
        require(key not in seen, 'duplicate opportunity')
        require(event['action']=='blocked' and event['reason']=='marketable',
                'not a marketable rejection')
        feed = Replay(src)
        state, events = advance(src['before'], end, src['bars'], feed)
        free, occupied = state['cash'], len(state['positions'])
        for row in events:
            if row == event:
                break
            require(row.get('reason') != 'book unavailable', 'earlier candidate unverified')
            if row['action']=='post':
                free -= row['amount']*(1+MAKER)
                occupied += 1
        else:
            raise ValueError('original event not reproduced')
        contract = feed.contract(coin)
        packet = dict(event=event, contract=contract, decision_book=feed.book(coin),
                      signal_close=src['bars'][coin][-1]['close'],
                      sizing=dict(instId=contract['instId'], at=event['at'],
                                  free_usdt=free, occupied=occupied, correlation_pass=True))
        result.update(status='unknown', candidate=key, decision_sha256=pin,
                      input_sha256=digest(bundle), packet=packet)
        later = bundle['observations']
        require(later['decision_sha256']==pin, 'unmatched observations')
        seq = -1
        for field in ('decision_book', 'placement_book', 'exit_book'):
            book = packet[field] if field=='decision_book' else later.get(field)
            if book is None:
                continue
            require(type(book['seqId']) is int and book['seqId'] > seq, 'book sequence')
            seq = book['seqId']
        for field in ('placement_book', 'entry_tape', 'exit_book', 'funding'):
            if field in later:
                packet[field] = later[field]
        verdict = shadow(packet)
        result.update(status=verdict['status'], reason=verdict.get('reason', 'covered'),
                      comparison=verdict)
    except (ValueError, TypeError, KeyError, IndexError, AttributeError, ArithmeticError) as err:
        result.update(reason=str(err))
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('bundle', type=Path)
    parser.add_argument('pin')
    parser.add_argument('--seen', action='append', default=[])
    args = parser.parse_args()
    with args.bundle.open('rb') as stream:
        raw = stream.read(MAX_INPUT+1)
    require(len(raw)<=MAX_INPUT, 'bundle too large')
    print(json.dumps(capture(json.loads(raw, object_pairs_hook=unique), args.pin, args.seen), allow_nan=False))
