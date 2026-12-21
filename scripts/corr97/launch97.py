"""One independent V12.97 OKX public-data paper ledger. No order interface."""
from datetime import datetime, timezone
import json
from pathlib import Path
import time

from engine96 import MARKETS, advance, seed, validate
from paper import BAR, DAY

START = int(datetime(2026, 12, 21, 15, 45, tzinfo=timezone.utc).timestamp()*1000)


def initial():
    return dict(seed(START, mode='corr', minutes=480), version='V12.97', role='paper')


def check(state):
    validate(state)
    identity = tuple(state[k] for k in ('version', 'role', 'start', 'mode', 'minutes'))
    if identity != ('V12.97', 'paper', START, 'corr', 480) or 'comparisons' in state:
        raise ValueError('wrong portfolio')


def portfolio(state, end, load):
    check(state)
    first = (state['next'] - 97*BAR)//DAY*DAY
    if end % BAR or not DAY <= end-first <= 58*DAY or end < state.get('observed_until', 0):
        raise ValueError('invalid recovery window')
    bars, rates = {}, {}
    for coin in MARKETS:
        b, r, _, hours = load(coin+'-USDT-SWAP', first, end)
        if (not b or b[0]['time'] != first or b[-1]['time']+BAR != end
                or hours not in (1, 2, 4, 8)
                or set(r) != set(range(first, end, hours*4*BAR))):
            raise ValueError('incomplete market '+coin)
        bars[coin], rates[coin] = b, r
    updated, events = advance(state, bars, rates)
    check(updated)
    updated.update(observed_until=end, status='warmup' if end <= START else 'observing')
    return updated, events


if __name__ == '__main__':
    from transfer import _load
    old = json.loads(Path('ledger/state.json').read_text())
    end = (int(time.time()*1000)-90000)//BAR*BAR
    result, events = portfolio(old, end, _load)
    out = Path('result')
    out.mkdir(exist_ok=True)
    for name, value in [('state', result), ('events', events)]:
        (out/(name+'.json')).write_text(json.dumps(value, sort_keys=True, allow_nan=False)+'\n')
    print('V12.97', result['status'], end, result['equity'], result['closed'], result['blocked'])
