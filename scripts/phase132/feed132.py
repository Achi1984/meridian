"""Public OKX USDT swap observations for the two V12.127–128 paper ledgers.

At midnight t the applicable V12.126 signal day is t-DAY. Its last completed
daily bar opened at t-2*DAY. Only the execution open and the funding owed on
existing positions may use t itself. Never splice in a different venue.
"""
from concurrent.futures import ThreadPoolExecutor
from math import fsum

from bar120 import DAY, OKX as ALIAS, frame, month, names
from feed108 import OKX, HOUR, checked, number, require
from fetch126 import cap
from model126 import breakout

COINS = tuple('ETH ADA LINK BCH DOT BNB DOGE UNI AVAX'.split())
VENUE = 'OKX USDT SWAP'
MINUTE = 60000


@checked
def opening(feed, symbol, t):
    rows = feed._get('market/history-candles', instId=symbol, bar='1m',
                     after=t+MINUTE, limit=1)
    require(len(rows) == 1 and int(rows[0][0]) == t and rows[0][8] == '1',
            'missing confirmed UTC open ' + symbol)
    # OKX may synthesize a candle without any transactions.
    number(rows[0][7])
    return number(rows[0][1])


@checked
def funding(feed, symbol, t):
    """Require both settlement boundaries and a full, uniform UTC schedule."""
    rows = feed._get('public/funding-rate-history', instId=symbol, after=t+1, limit=30)
    paid = {}
    for row in rows:
        at = int(row['fundingTime'])
        if at < t-DAY:
            continue
        require(row['instId'] == symbol and at <= t and at % HOUR == 0 and at not in paid,
                'invalid funding observation ' + symbol)
        rate = float(row['realizedRate'])
        require(abs(rate) < 1, 'invalid realized rate ' + symbol)
        paid[at] = rate
    ts = sorted(paid)
    require(len(ts) >= 4 and ts[0] == t-DAY and ts[-1] == t,
            'missing funding boundary ' + symbol)
    step = ts[1]-ts[0]
    require(step in (HOUR, 2*HOUR, 4*HOUR, 6*HOUR, 8*HOUR)
            and ts == list(range(t-DAY, t+1, step)), 'funding gap or cadence change ' + symbol)
    return [[at, paid[at]] for at in ts[1:]]


@checked
def daily(feed, symbol, cutoff):
    rows = feed._get('market/candles', instId=symbol, bar='1Dutc', after=cutoff, limit=201)
    require(rows, 'empty daily series ' + symbol)
    bars = {}
    for row in rows:
        at = int(row[0])
        require(at % DAY == 0 and at < cutoff and at not in bars and row[8] == '1',
                'invalid daily cutoff ' + symbol)
        o,h,l,c = map(number,row[1:5])
        require(l <= min(o,c) <= max(o,c) <= h, 'bad OHLC ' + symbol)
        bars[at] = [o,h,l,c,number(row[7])]
    return bars


def collect(t, held):
    feed = OKX()
    require(type(t) == int and t > DAY and t % DAY == 0 and t+MINUTE <= feed.now(),
            'unconfirmed or misaligned UTC cutoff')
    held = set(held)
    require(held <= set(COINS), 'unknown held coin')
    live = feed.instruments()
    require(set(COINS) <= live.keys(), 'missing paper instrument')
    opens = {c:opening(feed,live[c],t) for c in COINS}
    settlements = {c:funding(feed,live[c],t) for c in sorted(held)}
    rates = {c:fsum(r for _,r in events) for c,events in settlements.items()}

    cutoff = t-DAY
    caps = {}
    missing = []
    try:
        for k in sorted({month(cutoff),month(cutoff-DAY)}):
            caps[k] = cap(k)
        now, before = names(caps,cutoff), names(caps,cutoff-DAY)
    except (OSError,ValueError,TypeError,KeyError,IndexError,AssertionError):
        now, before = [], []
        missing.append('cap')
    coins = sorted(set(now+before+['BTC']) | set(COINS))

    def read(c):
        symbol = live.get(ALIAS.get(c,c))
        if not symbol:
            return c, {}
        try:
            return c, daily(feed,symbol,cutoff)
        except (ValueError,OSError):
            return c, None

    with ThreadPoolExecutor(4) as pool:
        bars = {}
        for c, data in pool.map(read,coins):
            if data is None:
                missing.append(c)
            bars[c] = data or {}
    closes = {c:{at:r[3] for at,r in data.items()} for c,data in bars.items()}
    prev = frame(closes,before,cutoff-DAY)
    detail = frame(closes,now,cutoff,prev)
    for c in COINS:
        if c not in missing and any(cutoff-i*DAY not in bars[c] for i in range(1,22)):
            missing.append(c)
    if missing or prev['raw'] == 'unknown':
        detail['phase'] = 'unknown'
    detail.update(venue=VENUE,cutoff=cutoff,source=caps.get(month(cutoff),{}).get('source'),
                  missing=missing,funding=settlements,prior_raw=prev['raw'])
    signals = sorted((-bars[c][cutoff-DAY][4],c,d) for c in COINS
                     if (d:=breakout(bars[c],cutoff)))
    return opens,rates,signals,detail['phase'],detail
