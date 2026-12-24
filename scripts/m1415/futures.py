"""Public USDT perpetual L2 diagnostics only. Never feed an execution model."""
import json
import math
import time
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import urlopen

CUTOFF = 1798761600000
URLS = {
    'bitget': 'https://api.bitget.com/api/v2/mix/market/merge-depth?symbol={}USDT&productType=USDT-FUTURES&precision=scale0&limit=15',
    'gate': 'https://api.gateio.ws/api/v4/futures/usdt/order_book?contract={}_USDT&limit=20',
}


def now():
    return time.time_ns() // 1_000_000


def validate(venue, payload, received):
    if received >= CUTOFF:
        raise ValueError('reserved')
    if venue == 'bitget':
        if payload['code'] != '00000':
            raise ValueError('provider')
        payload = payload['data']
        stamp = int(payload['ts'])
    elif venue == 'gate':
        raw = float(payload['update'])
        stamp = round(raw * 1000) if raw < 1e11 else int(raw)
        payload = {side: [(x['p'], x['s']) for x in payload[side]]
                   for side in ('asks', 'bids')}
    else:
        raise ValueError('venue')
    if not 0 <= received - stamp <= 60000:
        raise ValueError('timestamp')
    out = dict(updated_ms=stamp, age_ms=received-stamp)
    for side, sign in [('asks', 1), ('bids', -1)]:
        levels = [(float(p), float(q)) for p, q in payload[side]]
        if not 2 <= len(levels) <= 20 or not all(
                math.isfinite(x) and x > 0 for level in levels for x in level):
            raise ValueError('levels')
        if any(sign*(b[0]-a[0]) <= 0 for a,b in zip(levels, levels[1:])):
            raise ValueError('ordering')
        out[side] = levels
    bid, ask = out['bids'][0][0], out['asks'][0][0]
    if bid >= ask:
        raise ValueError('crossed')
    out['spread_bps'] = 20000*((ask-bid)/(ask+bid))
    return out


def sample(venue, coin):
    url = URLS[venue].format(coin)
    row = dict(venue=venue, market='USDT perpetual', size_unit='venue native', pair=coin+'/USDT', url=url, status='invalid')
    if now() >= CUTOFF - 30000:
        return dict(row, status='reserved')
    try:
        with urlopen(url, timeout=8) as response:
            payload = json.loads(response.read(65536))
        row['received_ms'] = now()
        row.update(validate(venue, payload, row['received_ms']))
        row['status'] = 'ok'
    except HTTPError as exc:
        row['status'] = f'HTTP {exc.code}'
    except (OSError, KeyError, TypeError, ValueError, OverflowError) as exc:
        row['status'] = str(exc) if type(exc) is ValueError and str(exc) in (
            'reserved', 'provider', 'timestamp', 'levels', 'ordering', 'crossed'
        ) else type(exc).__name__
    return row


if __name__ == '__main__':
    rows = [sample(v, c) for v in URLS for c in ('ENA', 'ALGO')]
    Path('futures.json').write_text(json.dumps(rows, allow_nan=False, indent=2))
