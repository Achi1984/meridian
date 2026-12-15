"""Public ETF chart input and the frozen December intermarket hypothesis."""
from datetime import date, datetime, time, timedelta
from math import isfinite
import json
from urllib.parse import urlencode, quote
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

NY = ZoneInfo('America/New_York')
SYMBOLS = ('SPY', 'GLD', 'SLV', 'UUP')


def fetch_chart(symbol, *, interval='1d', span='1mo'):
    params = urlencode(dict(interval=interval, range=span, events='div,splits',
                            includeAdjustedClose='true'))
    for host in ('query1', 'query2'):
        url = f'https://{host}.finance.yahoo.com/v8/finance/chart/{quote(symbol, safe="")}?{params}'
        try:
            request = Request(url, headers={'User-Agent': 'Mozilla/5.0', 'Accept': 'application/json'})
            with urlopen(request, timeout=12) as response:
                chart = json.load(response)['chart']
            if chart['error'] or chart['result'][0]['meta']['symbol'] != symbol:
                raise ValueError('chart identity or provider error')
            return chart['result'][0]
        except (OSError, KeyError, IndexError, TypeError, ValueError):
            if host == 'query2':
                raise


def sessions(at):
    local = datetime.fromtimestamp(at, NY)
    # This fixed experiment covers December 6–20, 2026. All weekdays needed
    # (including the two warmup dates) are regular US equity sessions.
    if not date(2026, 12, 5) <= local.date() <= date(2026, 12, 20):
        raise ValueError('outside frozen calendar')
    day = local.date()
    if local.time() < time(17):  # one full hour after regular-session close
        day -= timedelta(days=1)
    result = []
    while len(result) < 2:
        if day.weekday() < 5:
            result.append(day)
        day -= timedelta(days=1)
    return result[::-1]


def session_return(chart, dates):
    if chart['meta']['exchangeTimezoneName'] != 'America/New_York' or chart['meta']['currency'] != 'USD':
        raise ValueError('unexpected venue timezone/currency')
    stamps = chart['timestamp']
    closes = chart['indicators']['adjclose'][0]['adjclose']
    if len(stamps) != len(closes):
        raise ValueError('misaligned daily history')
    by_day = {}
    for stamp, close in zip(stamps, closes):
        day = datetime.fromtimestamp(stamp, NY).date()
        if day in dates:
            if day in by_day or type(close) not in (int, float) or not isfinite(close) or close <= 0:
                raise ValueError('duplicate or invalid close')
            by_day[day] = close
    if set(by_day) != set(dates):
        raise ValueError('expected completed session missing')
    return {'closes': [by_day[d] for d in dates], 'return': by_day[dates[1]] / by_day[dates[0]] - 1}


def context(at, fetch=fetch_chart):
    dates = sessions(at)
    readings, errors = {}, {}
    for symbol in SYMBOLS:
        try:
            readings[symbol] = session_return(fetch(symbol), dates)
        except (OSError, KeyError, IndexError, TypeError, ValueError, OverflowError) as exc:
            errors[symbol] = type(exc).__name__ + ': ' + str(exc)[:160]
    result = dict(source='Yahoo ETF adjusted closes', sessions=[d.isoformat() for d in dates],
                  readings=readings, errors=errors, allow=None)
    if not errors:
        ret = {k: v['return'] for k, v in readings.items()}
        votes = [ret['SPY'] > 0, ret['UUP'] < 0, ret['SLV'] > ret['GLD']]
        result.update(votes=votes, allow=sum(votes) >= 2)
    return result
