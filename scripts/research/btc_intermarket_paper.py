"""One prospective BTC spot decision per UTC day. Independent 100 USDT episodes."""
from datetime import datetime, timezone
from math import isfinite
from pathlib import Path
import json
import sys
import time

from intermarket_context import context

DAY = 86400
START = 1796515200  # Dec 6 00 UTC
END = START + 14 * DAY
FEE = .001  # modeled each side; observed spread is in prices
SLIP = .0003
SIZE = 100
VERSION = 'btc-intermarket-dec06-v1'


def signal(read, now):
    end = int(now // DAY * DAY)
    wanted = [(end-i*DAY)*1000 for i in (2, 1)]
    rows = read('market/history-candles', instId='BTC-USDT', bar='1Dutc', limit=4)
    closes = {}
    for row in rows:
        at = int(row[0])
        if at not in wanted or row[-1] != '1':
            continue
        close = float(row[4])
        if at in closes or not isfinite(close) or close <= 0:
            raise ValueError('duplicate or invalid BTC daily close')
        closes[at] = close
    a, b = [closes[k] for k in wanted]
    return dict(through=end, closes=[a, b], long=b>a)


def quote(read, now, after, sleep):
    for attempt in range(3):
        data = read('market/books', instId='BTC-USDT', sz=1)[0]
        received = now()
        stamp = int(data['ts'])/1000
        bid, bid_qty = map(float, data['bids'][0][:2])
        ask, ask_qty = map(float, data['asks'][0][:2])
        if not (all(isfinite(x) and x > 0 for x in (ask, bid, ask_qty, bid_qty)) and bid < ask):
            raise ValueError('invalid BTC book')
        if after <= stamp <= received and received - stamp <= 10:
            return dict(exchangeAt=stamp, receivedAt=received, ask=ask, askQty=ask_qty,
                        bid=bid, bidQty=bid_qty)
        if attempt != 2:
            sleep(.5)
    raise ValueError('book stale or predates decision')


def aggregate(state):
    done = [p for p in state['days'].values() if p.get('exit')]
    paired = [p for p in done if p['context']['allow'] is not None]
    return dict(decisions=len(state['days']), closedBaseline=len(done), paired=len(paired),
                closedContextUnknown=len(done)-len(paired),
                open=sum(p.get('entry') is not None and not p.get('exit') for p in state['days'].values()),
                baselineAllNet=sum(p['net'] for p in done),
                pairedBaselineNet=sum(p['net'] for p in paired),
                pairedFilterNet=sum(p['net'] for p in paired if p['context']['allow']),
                filteredOut=sum(not p['context']['allow'] for p in paired))


def run(state, read, *, now=time.time, sleep=time.sleep, get_context=context):
    if state['version'] != VERSION:
        raise ValueError('unexpected study version')
    at = now()
    day = int(at//DAY*DAY)
    key = datetime.fromtimestamp(day, timezone.utc).date().isoformat()
    errors = []

    def failed(stage, exc):
        errors.append(dict(stage=stage, at=now(), reason=type(exc).__name__+': '+str(exc)[:160]))

    for label, p in state['days'].items():
        if not p.get('entry') or p.get('exit') or at < p['exitDue']:
            continue
        try:
            book = quote(read, now, p['exitDue'], sleep)
            if book['bidQty'] < p['qty']:
                raise ValueError('insufficient exit depth')
            p['net'] = p['qty'] * book['bid'] * (1-SLIP) * (1-FEE) - SIZE
            p['exit'] = book
            p['delaySeconds'] = book['exchangeAt'] - p['exitDue']
        except (OSError, KeyError, ValueError, IndexError, TypeError) as exc:
            failed('exit '+label, exc)

    if START <= day < END and key not in state['days'] and 6*3600 <= at-day < 12*3600:
        try:
            market = signal(read, at)
            env = get_context(at)
            decision = now()
            episode = dict(signal=market, context=env, decisionAt=decision)
            if market['long']:
                book = quote(read, now, decision, sleep)
                qty = SIZE/(book['ask']*(1+SLIP)*(1+FEE))
                if qty > book['askQty']:
                    raise ValueError('insufficient entry depth')
                episode.update(entry=book, qty=qty, exitDue=day+DAY+6*3600)
            state['days'][key] = episode
        except (OSError, KeyError, ValueError, IndexError, TypeError) as exc:
            failed('entry '+key, exc)
    if errors:
        state['failures'].extend(errors)
    state['lastCheckedAt'] = now()
    state['summary'] = aggregate(state)
    return state


if __name__ == '__main__':
    from okx_rejection_paper import read
    path = Path(sys.argv[1])
    state = json.loads(path.read_text()) if path.exists() else dict(version=VERSION, days={}, failures=[])
    run(state, read)
    path.write_text(json.dumps(state, allow_nan=False, indent=2)+'\n')
    print(json.dumps(state['summary']))
