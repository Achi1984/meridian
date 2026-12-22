"""Research gates for V12.115–120. Pure account rules and public settled rates.

Each wall belongs to a single paper balance. Daily and peak thresholds are
observed at closed 15m candles. A gap through a threshold may exceed it.
The funding screen estimates adverse carry; it never replaces actual funding.
"""
from math import fsum, isfinite

BAR = 900_000
HOUR = 4*BAR
DAY = 24*HOUR
MAKER = .0002
TAKER = .0007
MAX_CARRY = .001
MAX_POSITIONS = 3


def init_wall(initial=1000.):
    if not isfinite(initial) or initial <= 0:
        raise ValueError('initial equity')
    return dict(peak=float(initial), day_start=float(initial), day=None,
                last_ms=None, last_equity=float(initial), halted=False,
                paused=False, daily_halts=0)


def mark_wall(wall, end_ms, equity):
    """Update after a candle, returning the reason to flatten or None.

    UTC midnight closes the previous day. The next candle starts its day
    from that close. The permanent halt cannot be cleared by a later gain.
    """
    if (type(end_ms) is not int or end_ms <= 0 or end_ms % BAR or not isfinite(equity)
            or not isfinite(wall['peak']) or wall['peak'] <= 0
            or not isfinite(wall['day_start']) or not isfinite(wall['last_equity'])
            or (wall['last_ms'] is not None and end_ms < wall['last_ms'])):
        raise ValueError('invalid wall checkpoint')
    if wall['last_ms']==end_ms and wall['last_equity']!=equity:
        raise ValueError('conflicting equity at same close')
    day=(end_ms-1)//DAY
    if day!=wall['day']:
        wall.update(day=day,day_start=wall['last_equity'],paused=False)
    peak=max(wall['peak'],equity)
    wall.update(last_ms=end_ms,last_equity=equity,peak=peak)
    if wall['halted'] or equity <= .85*peak:
        wall['halted']=True
        return 'halt'
    if not wall['paused'] and equity <= .97*wall['day_start']:
        wall['daily_halts']+=1
        wall['paused']=True
    return 'daily' if wall['paused'] else None


def entry_block(wall, end_ms, now_ms, occupied_count, book_ms):
    """Check latest account mark, day/peak blocks, active slots and L2 clock."""
    if wall['halted']:
        return 'halt'
    if wall['paused']:
        return 'daily'
    if type(end_ms) is not int or end_ms != wall['last_ms'] or end_ms % BAR:
        return 'unmarked'
    if type(occupied_count) is not int or not 0 <= occupied_count < MAX_POSITIONS:
        return 'capacity'
    if type(now_ms) is not int or not 0 <= now_ms-end_ms <= 600_000:
        return 'late'
    if type(book_ms) is not int or not -1000 <= now_ms-book_ms <= 30_000:
        return 'stale book'
    return None


def size_cap(mode, equity, available, atr_dist=None, side='short',
             limit=200., entry_fee=MAKER):
    """USDT notional ceiling before lot rounding. Fixed has no stop-loss cap.

    Adaptive risks 0.5% of marked equity inclusive of entry and exit costs
    at the stop price. Funding, gap slippage and liquidation are not bounded.
    """
    if (mode not in ('adaptive','fixed') or side not in ('short','long')
            or not all(isfinite(x) for x in (equity,available,limit,entry_fee))
            or limit <= 0 or not 0 <= entry_fee < 1):
        raise ValueError('invalid sizing inputs')
    if min(equity,available)<=0:
        return 0.
    cap=min(limit,available/(1+entry_fee))
    if mode=='fixed':
        return cap
    if atr_dist is None or not isfinite(atr_dist) or not .01<=atr_dist<=.08:
        raise ValueError('invalid ATR distance')
    factor=1+atr_dist if side=='short' else 1-atr_dist
    return min(cap,.005*equity/(atr_dist+entry_fee+factor*TAKER))


def funding_gate(side, end_ms, settlements):
    """Only [end−24h, end) is visible. Positive carry is a cost for this side.

    Normalize the last payment to 8 hours, compare against 24h total / 3,
    and reject the worse estimate above 10bp. Require an unbroken cadence.
    """
    if side not in ('long','short') or type(end_ms) is not int or end_ms%BAR:
        raise ValueError('side or funding cutoff')
    bad=dict(block='funding unknown',n=0,carry8=None,latest8=None,mean8=None,asof=None)
    try:
        rows=sorted((t,float(r)) for t,r in settlements if end_ms-DAY<=t<end_ms)
        n=len(rows)
        if n<3 or any(type(t) is not int or t%HOUR or not abs(r)<1 for t,r in rows):
            return bad
        step=rows[-1][0]-rows[-2][0]
        if (step not in (HOUR,2*HOUR,4*HOUR,6*HOUR,8*HOUR) or n*step!=DAY
                or end_ms-rows[-1][0]>step or
                any(b[0]-a[0]!=step for a,b in zip(rows,rows[1:]))):
            return bad
    except (TypeError,ValueError,OverflowError):
        return bad
    sign=1 if side=='long' else -1
    latest=sign*rows[-1][1]*(8*HOUR/step)
    mean=sign*fsum(r for t,r in rows)/3
    adverse=max(latest,mean)
    return dict(block='funding costly' if adverse>MAX_CARRY else None,
                n=n,carry8=adverse,latest8=latest,mean8=mean,asof=rows[-1][0])


def load_settlements(feed, coin, end_ms):
    """Public OKX swap history only. Return [] on feed failure (unknown gate)."""
    try:
        symbol=feed.instruments()[coin]
        rows=feed._get('public/funding-rate-history',instId=symbol,limit=60)
        if not rows or any(row['instId']!=symbol for row in rows):
            return []
        return [(int(row['fundingTime']),float(row['realizedRate'])) for row in rows
                if end_ms-2*DAY <= int(row['fundingTime']) < end_ms]
    except (ValueError,TypeError,OverflowError,KeyError,OSError,AttributeError):
        return []
