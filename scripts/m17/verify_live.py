"""M17.08: independent, read-only cross-check of closed spot candles."""
from datetime import datetime, timezone
from fractions import Fraction
from math import isfinite

HOUR = 3600000
PAIR = {'BTC-USDT': 'ETH-USDT', 'ETH-USDT': 'BTC-USDT'}


def _prices(bars, step):
    result = {}
    last = None
    for bar in bars:
        t = bar['openTime']
        if (type(t) is not int or t < 0 or t % step or
                (last is not None and t != last + step) or
                t + step >= 1798758000000 or bar.get('closed', True) is not True):
            raise ValueError('invalid candle time')
        o, h, l, c, v = (bar[k] for k in ('open', 'high', 'low', 'close', 'quoteVolume'))
        if (not all(type(x) in (float, int) and isfinite(x) for x in (o,h,l,c,v))
                or not 0 < l <= min(o,c) <= max(o,c) <= h or v < 0):
            raise ValueError('invalid candle values')
        result[t] = (o,h,l,c)
        last = t
    return result


def _check(market):
    hours = _prices(market[1], HOUR)
    bars = _prices(market[4], 4*HOUR)
    if len(bars) < 43 or not hours:
        raise ValueError('insufficient candles')
    latest = max(bars)
    if not latest + 3*HOUR <= max(hours) < latest + 7*HOUR:
        raise ValueError('different last completed periods')
    for t, values in bars.items():
        if t < min(hours):
            continue
        a, b, c, d = [hours[t+i*HOUR] for i in range(4)]
        if (a[0], max(a[1],b[1],c[1],d[1]), min(a[2],b[2],c[2],d[2]), d[3]) != values:
            raise ValueError(f'OHLC discrepancy at {t}')
    if min(hours) > latest:
        raise ValueError('no complete overlapping candle')
    close = Fraction(str(bars[latest][3]))
    base = Fraction(str(bars[latest-24*HOUR][3]))
    return latest, 100*(close-base)/base


def verify(symbol, markets, signals):
    """Raise ValueError on a mismatch. Independent exact percentage comparisons."""
    try:
        t, move = _check(markets[symbol])
        peer_t, peer = _check(markets[PAIR[symbol]])
        if t != peer_t:
            raise ValueError('partner is not synchronized')
        bars = markets[symbol][4]
        volumes = sorted(Fraction(str(b['quoteVolume'])) for b in bars[-43:-1])
        high_volume = Fraction(str(bars[-1]['quoteVolume'])) > volumes[20]+volumes[21]
        day = datetime.fromtimestamp((t+4*HOUR)//1000, timezone.utc).isoweekday()
        rules = {'lag': peer >= move+4, 'lead': peer >= 4 and 0 <= move <= 2,
                 'surge': move >= 5 and high_volume, 'rebound': move <= -5,
                 'weekend': day in (6,7) and move <= -3}
        expected = {name for name, match in rules.items() if match}
        if expected != signals:
            raise ValueError(f'trigger discrepancy for {symbol}, expected {sorted(expected)}')
    except (KeyError, TypeError, IndexError, OverflowError) as exc:
        raise ValueError('invalid market inputs') from exc
