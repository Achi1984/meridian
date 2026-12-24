"""Offline M14.15 spread veto on documented Maker108 orders, protocol #2411.

The existing 8 bp ceiling is stricter. Preserve the 10 bp hypothesis and
measure the incremental effect only. No replacement fills or reinvestment.
"""
import json
from math import fsum, isfinite
from pathlib import Path

CUTOFF = 1798761600000


def check(ok):
    if not ok:
        raise ValueError('inconsistent or out-of-scope Maker108 ledger')


def audit(state, events):
    end = state['observed_until']
    check(state['live'] is False and state['mode'] == 'maker' and
          0 < state['start'] <= end < CUTOFF)
    posts, fills, exits, expired = {}, {}, {}, {}
    actions = {'post': posts, 'fill': fills, 'exit': exits, 'expired': expired}
    for e in events:
        for record in [e, e.get('order', {}), e.get('position', {})]:
            for field in ('signal', 'at', 'until', 'exchange_ms'):
                if field in record:
                    check(0 < record[field] < CUTOFF)
        kind = e['action']
        if kind not in actions:
            continue
        key = (e['coin'], e.get('order', e.get('position', e))['signal'])
        check(state['start'] <= key[1] <= end and key not in actions[kind])
        actions[kind][key] = e

    pending = {(c, p['signal']): p for c, p in state['pending'].items()}
    positions = {(c, p['signal']): p for c, p in state['positions'].items()}
    check((len(posts), len(fills), len(exits), len(expired)) ==
          (state['orders'], state['fills'], state['closed'], state['expired']))
    check(posts.keys() == fills.keys() | expired.keys() | pending.keys() and
          len(posts) == len(fills)+len(expired)+len(pending))
    check(fills.keys() == exits.keys() | positions.keys() and
          len(fills) == len(exits)+len(positions))

    wide = set()
    for key, e in posts.items():
        bid, ask = e['bid'], e['ask']
        check(0 < bid < ask and isfinite(ask) and key[1] <= e['at'] and
              0 <= e['at']-e['exchange_ms'] <= 30000)
        spread = 10000*(ask-bid)/((ask+bid)/2)
        check(abs(spread-e['spread_bp']) < 1e-8)
        if e['spread_bp'] > 10:
            wide.add(key)
        order = (pending[key] if key in pending else
                 (fills[key] if key in fills else expired[key])['order'])
        check(dict(order, action='post') == e)
        if key in fills:
            f = fills[key]
            p = exits[key]['position'] if key in exits else positions[key]
            check(e['at'] <= f['at'] == p['at'] <= end and
                  f['qty'] == p['qty'] and e['limit'] == p['entry'])
            if key in exits:
                check(f['at'] < exits[key]['at'] <= end)
    original = fsum(e['net'] for e in exits.values())
    check(abs(original-state['realized']) < 1e-6)
    filtered = fsum(e['net'] for k, e in exits.items() if k not in wide)
    return dict(posts=len(posts), filled=len(fills), closed=len(exits),
                expired=len(expired), open_fills=len(positions), pending=len(pending),
                max_post_bp=max((x['spread_bp'] for x in posts.values()), default=None),
                vetoed_posts=len(wide), vetoed_fills=len(wide & fills.keys()),
                vetoed_closed=len(wide & exits.keys()), original=original,
                filtered=filtered, delta=filtered-original)


def read(folder):
    state = json.loads((folder/'state.json').read_text())
    events = (e for f in sorted((folder/'events').glob('*.json'))
              for e in json.loads(f.read_text()))
    return audit(state, events)


if __name__ == '__main__':
    import sys
    print(json.dumps(read(Path(sys.argv[1])), allow_nan=False))
