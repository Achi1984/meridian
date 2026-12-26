"""M19.124. Prior UTC-day runner short, offline OKX 15m research only.

Signals use closed bars of the prior day. The ungated control and the
four-hour exhaustion test choose the same winner. Funding uses settlement
opens with the short sign. Position sizing is external to this stream.
"""
from fractions import Fraction
from hashlib import sha256
import json
import math
from pathlib import Path

from history import guard, M

NAMES = ('ADA', 'DOGE', 'ETH', 'SOL', 'XRP')
START = 1704067200000
END = 1797811200000
STEP = 15*M
DAY = 96*STEP
DIGEST = '1bd91572bc193de99c5be87cc1a7af0af57b9ca756c19ffb99d1e4e99ec862e8'


def select(prior):
    """Symbol -> (day open, final 4h open, day close). No runner-up."""
    if not prior or any(not 0 < price < math.inf for row in prior.values() for price in row):
        raise ValueError('prior day')
    ratios = {s: Fraction(str(c))/Fraction(str(o)) for s,(o,_,c) in prior.items()}
    winner = max(sorted(prior), key=ratios.get)
    if ratios[winner] < Fraction(105,100):
        return None, False
    _, late, close = prior[winner]
    return winner, close <= late


def short_row(t, entry, exit_price, settlements):
    """Simple return on entry notional, positive funding benefits a short."""
    end = t + 48*STEP
    guard(end)
    if not (START <= t < end < END and t % DAY == STEP and
            0 < entry < math.inf and 0 < exit_price < math.inf):
        raise ValueError('short window')
    carry = 0.
    seen = set()
    for ts, mark, rate in settlements:
        guard(ts)
        if ts in seen or not 0 < mark < math.inf or not math.isfinite(rate):
            raise ValueError('funding event')
        seen.add(ts)
        if t < ts <= end:
            carry += mark*rate
    returns = [(entry-exit_price+carry-(entry+exit_price)*bp/10000)/entry
               for bp in (7,14)]
    return t, end, *returns


def journal(root=Path('/tmp')):
    """Return one candidate per threshold-crossing day, including control-only."""
    guard(END)
    digest = sha256()
    panels = {}
    grid = list(range(START,END,STEP))
    for symbol in NAMES:
        path = Path(root)/('m193' if symbol=='ETH' else 'm195transfer')/(symbol+'.json')
        raw = path.read_bytes()
        digest.update(raw)
        data = json.loads(raw)
        bars = data['bars']
        rates = {int(k):v for k,v in data['rates'].items()}
        if ([b['time'] for b in bars] != grid or sorted(rates) != grid[::32]
                or any(not b['volume']>0 for b in bars)):
            raise ValueError('incomplete panel')
        panels[symbol] = ([b['open'] for b in bars], [b['close'] for b in bars], rates)
        del bars, data, raw
    if digest.hexdigest() != DIGEST:
        raise ValueError('unrecognized transfer panel')
    for i in range(96, len(grid), 96):
        pick, passed = select({s:(o[i-96],o[i-16],c[i-1]) for s,(o,c,_) in panels.items()})
        if pick is None:
            continue
        prices,_,rates = panels[pick]
        # Settlement at 00:00 precedes entry. The 08:00 event is in the trade.
        events = [(grid[j],prices[j],rates[grid[j]]) for j in (i,i+32)]
        yield pick, passed, short_row(grid[i+1],prices[i+1],prices[i+49],events)


def streams(root=Path('/tmp')):
    result = {'Short':[], 'Control':[]}
    for _, passed, row in journal(root):
        result['Control'].append(row)
        if passed:
            result['Short'].append(row)
    return result
