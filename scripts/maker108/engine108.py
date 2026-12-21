"""V12.103 paper only. Public data in, JSON checkpoint and audit events out.

Only place virtual orders against a currently observed book, never replay a
missed entry. Settle the prior window from subsequent aggressive sells. No
exchange order API. The caller must commit the checkpoint and events together.
"""
from copy import deepcopy
from math import fsum, isclose, isfinite
from statistics import median
from decimal import Decimal
# Freeze V12.103 independently of later edits to other bots.
BAR = 900_000
FEE = .0007


def signal(bars,i):
    if i<97:
        raise ValueError('insufficient lookback')
    b=bars[i-1]
    return (b['high']>=1.02*bars[i-4]['open'] and b['close']<b['open'] and
            b['close']<=.995*b['high'] and
            b['volume']>=1.5*median(x['volume'] for x in bars[i-97:i-1]))

MAKER = .0002
HOLD = 32 * BAR
GRACE = 600_000


def initial(start_ms):
    state = dict(version='V12.103', role='paper', live=False, mode='maker',
                 minutes=480, initial=5000, start=start_ms, observed_until=0,
                 status='warmup', positions={}, pending={}, cash=5000., free=5000.,
                 equity=5000., net=0., realized=0., cost=0., funding=0.,
                 equity_stress=5000., peak=5000., max_dd=0., closed=0, blocked=0,
                 orders=0, fills=0, partials=0, expired=0, missed=0)
    validate(state)
    return state


def same(a, b):
    return isclose(a, b, abs_tol=1e-7, rel_tol=1e-11)


def validate(s):
    if (s['version'] != 'V12.103' or s['role'] != 'paper' or s['live'] is not False
            or s['mode'] != 'maker' or s['minutes'] != 480 or s['initial'] != 5000
            or any(type(s[k]) != int or s[k] < 0 or s[k] % BAR for k in ('start','observed_until'))
            or any(type(s[k]) != int or s[k] < 0 for k in
                   ('closed','blocked','orders','fills','partials','expired','missed'))
            or any(not isfinite(s[k]) for k in ('cash','free','equity','net','realized',
                       'cost','funding','equity_stress','peak','max_dd'))
            or s['cost'] < 0 or s['peak'] < max(5000, s['equity'])
            or s['max_dd'] + 1e-8 < 100*(1-s['equity']/s['peak'])):
        raise ValueError('invalid maker state')
    orders, held, end = s['pending'], s['positions'], s['observed_until']
    if (orders.keys() & held.keys() or len(orders)+len(held) > 5
            or s['fills'] != s['closed']+len(held) or s['partials'] > s['fills']
            or s['orders'] != s['expired']+s['fills']+len(orders)):
        raise ValueError('invalid order counts')
    reserved = 0.
    for o in orders.values():
        if not (o['signal'] == end >= s['start'] and end <= o['at'] <= end+GRACE
                and o['limit'] > 0 and o['queue'] >= 0 and 0 < o['amount'] <= 1000
                and o['lot'] > 0 and o['lots'] >= 1 and same(o['lots']*o['lot']*o['limit'], o['amount'])):
            raise ValueError('invalid virtual order')
        reserved += o['amount']*(1+MAKER)
    cash = 5000+s['realized']
    equity, exit_fee = s['cash'], 0.
    for p in held.values():
        if not (s['start'] <= p['signal'] < end < p['signal']+HOLD
                and p['signal'] < p['at'] < p['signal']+BAR and p['mark'] > 0
                and p['entry'] > 0 and 0 < p['amount'] <= 1000
                and same(p['entry']*p['qty'], p['amount'])):
            raise ValueError('invalid maker position')
        cash -= p['amount']*(1+MAKER)+p['funding']
        equity += p['qty']*p['mark']*(1-FEE)
        exit_fee += p['qty']*p['mark']*FEE
    if not (same(cash, s['cash']) and same(cash-reserved, s['free'])
            and same(equity, s['equity']) and same(equity-5000, s['net'])
            and same(equity-s['cost']-exit_fee, s['equity_stress'])):
        raise ValueError('ledger discrepancy')


def correlated(a, b):
    def center(series):
        r = [series[i]['close']/series[i-1]['close']-1 for i in range(-96, 0)]
        mu = fsum(r)/96
        return [v-mu for v in r]
    x, y = center(a), center(b)
    den = (fsum(v*v for v in x)*fsum(v*v for v in y))**.5
    return den == 0 or fsum(u*v for u,v in zip(x,y)) >= .65*den


def inspect_book(book, close, tick):
    bids, asks = book['bids'], book['asks']
    if (not bids or not asks or not 0 <= book['time']-book['T'] <= 30_000
            or any(not (isfinite(x) and x > 0) for side in (bids, asks) for row in side for x in row)
            or any(x[0] <= y[0] for x,y in zip(bids, bids[1:]))
            or any(x[0] >= y[0] for x,y in zip(asks, asks[1:]))):
        raise ValueError('invalid book')
    bid, ask = bids[0][0], asks[0][0]
    mid = (bid+ask)/2
    tick = Decimal(str(tick))
    if tick <= 0 or bid >= ask:
        raise ValueError('invalid market')
    limit = float((Decimal(str(close))*Decimal('.9995')//tick)*tick)
    return dict(at=book['time'], exchange_ms=book['T'], bid=bid, ask=ask,
                spread_bp=10000*(ask-bid)/mid, limit=limit, deepest=bids[-1][0],
                bid_usdt=fsum(x*q for x,q in bids if x >= mid*.998),
                ask_usdt=fsum(x*q for x,q in asks if x <= mid*1.002),
                queue=fsum(q for x,q in bids if x == limit))


def settle_orders(s, feed, events):
    for coin,o in sorted(s['pending'].items()):
        # First 1s after observation is excluded to model placement latency.
        start, stop = o['at']+1000, o['signal']+BAR
        trades = feed.trades(coin, start, stop-1)
        queue, limit = o['queue'], o['limit']
        wanted = o['lots']*o['lot']
        qty, first, last = 0., None, None
        for row in trades:
            t, price, size = row['T'], float(row['p']), float(row['q'])
            if (not start <= t < stop or not isfinite(price) or price <= 0
                    or not isfinite(size) or size < 0 or type(row['m']) != bool
                    or (last and (row['a'] <= last[0] or t < last[1]))):
                raise ValueError('invalid trade tape')
            last = (row['a'], t)
            if not row['m'] or price > limit or size == 0:
                continue
            if price < limit:
                queue = 0.
            ahead = min(size, queue)
            queue -= ahead
            if size-ahead >= .5*o['lot']:
                first = first or t
                qty = min(wanted, qty+size-ahead)
                if qty >= wanted:
                    break
        del s['pending'][coin]
        lots = min(o['lots'], int(qty/o['lot']+1e-8))
        qty = lots*o['lot']
        if lots == 0:
            s['expired'] += 1
            events.append(dict(action='expired', coin=coin, order=o, remaining_queue=queue))
            continue
        amount = min(o['amount'], qty*limit)
        fee = amount*MAKER
        s['cost'] += fee
        s['cash'] -= amount+fee
        s['fills'] += 1
        s['partials'] += int(lots < o['lots'])
        s['positions'][coin] = dict(signal=o['signal'], at=first, entry=limit,
                                    qty=qty, amount=amount, funding=0.)
        events.append(dict(action='fill', coin=coin, order=o, at=first, qty=qty,
                           partial=lots < o['lots'], amount=amount, fee=fee, last_trade=last[0]))


def settle_positions(s, end, bars, feed, events):
    for coin,p in sorted(s['positions'].items()):
        until = min(end, p['signal']+HOLD)
        mark = bars[coin][-1-(end-until)//BAR]['close']
        p['mark'] = mark
        start = max(s['observed_until'], p['at'])+1
        seen = set()
        for row in feed.funding(coin, start, until):
            t = row['fundingTime']
            rate, price = float(row['fundingRate']), float(row['markPrice'])
            if not (start <= t <= until and t not in seen and abs(rate) < 1 and 0 < price < float('inf')):
                raise ValueError('invalid funding')
            seen.add(t)
            paid = p['qty']*price*rate
            p['funding'] += paid
            s['funding'] += paid
            s['cash'] -= paid
            events.append(dict(action='funding', coin=coin, at=t, price=price, rate=rate, paid=paid))
        if until == p['signal']+HOLD:
            value = p['qty']*mark
            fee = value*FEE
            cost = fee+p['amount']*MAKER
            net = value-p['amount']-cost-p['funding']
            s['cash'] += value-fee
            s['cost'] += fee
            s['realized'] += net
            s['closed'] += 1
            del s['positions'][coin]
            events.append(dict(action='exit', coin=coin, at=until, position=p,
                               cost=cost, net=net, stress=net-cost))


def place(s, end, bars, feed, events):
    candidates = []
    for c,b in bars.items():
        ref = median(x['volume'] for x in b[-97:-1])
        if c not in s['positions'] and ref > 0 and signal(b, len(b)):
            candidates.append((-b[-1]['volume']/ref,c))
    s['free'] = s['cash']
    for strength,c in sorted(candidates):
        b = bars[c]
        occupied = s['positions'].keys() | s['pending'].keys()
        audit = dict(coin=c, signal=end, relative_volume=-strength,
                     quote=b[-1]['quote'], day=fsum(x['quote'] for x in b[-96:]))
        reason = None
        try:
            tick, lot, minimum = feed.tick(c), feed.lot(c), feed.minimum(c)
            if not (isfinite(lot) and isfinite(minimum) and lot > 0 and minimum > 0):
                raise ValueError('invalid contract')
            audit.update(inspect_book(feed.book(c), b[-1]['close'], tick))
        except (ValueError, OSError):
            reason = 'book unavailable'
        else:
            if not end <= audit['at'] <= end+GRACE:
                reason = 'late'
            elif audit['quote'] < 100000 or audit['day'] < 10000000:
                reason = 'volume'
            elif len(occupied) >= 5 or s['free'] < 10*(1+MAKER):
                reason = 'capacity'
            elif any(correlated(b, bars[d]) for d in occupied):
                reason = 'correlation'
            elif audit['spread_bp'] > 8:
                reason = 'spread'
            elif min(audit['bid_usdt'], audit['ask_usdt']) < 5000:
                reason = 'depth'
            elif audit['limit'] >= audit['ask']:
                reason = 'marketable'
            elif audit['limit'] < audit['deepest']:
                reason = 'queue unknown'
            else:
                cap = min(1000., s['free']/(1+MAKER))
                unit = Decimal(str(lot))*Decimal(str(audit['limit']))
                lots = int(Decimal(str(cap))//unit)
                amount = float(unit*lots)
                if lots*lot < minimum or amount < 10:
                    reason = 'minimum'
                else:
                    audit.update(lots=lots, lot=lot)
        if reason:
            s['blocked'] += 1
            events.append(dict(action='blocked', reason=reason, **audit))
        else:
            s['pending'][c] = dict(amount=amount, **audit)
            s['orders'] += 1
            s['free'] -= amount*(1+MAKER)
            events.append(dict(action='post', amount=amount, **audit))


def advance(state, end, bars, feed):
    validate(state)
    previous = state['observed_until']
    if type(end) != int or end < previous or end % BAR or end > feed.now():
        raise ValueError('invalid cutoff')
    s, events = deepcopy(state), []
    if end == previous:
        return s, events
    if not bars or not (s['positions'].keys() | s['pending'].keys()) <= bars.keys():
        raise ValueError('missing markets')
    for coin,b in bars.items():
        if len(b) < 97 or any(
                x['time'] != end+(i-len(b))*BAR or not (0 < x['low'] <= min(x['open'],x['close'])
                <= max(x['open'],x['close']) <= x['high'] and x['volume'] >= 0 and x['quote'] >= 0)
                or any(not isfinite(x[k]) for k in ('high','open','close','low','volume','quote'))
                for i,x in enumerate(b)):
            raise ValueError('invalid bars '+coin)
        if coin in s['positions'] or coin in s['pending']:
            if previous < b[0]['time']:
                raise ValueError('recovery window exceeded')
    if end >= s['start']:
        missed = (end-max(s['start'],previous+BAR))//BAR
        if missed > 0:
            s['missed'] += missed
            events.append(dict(action='missed', windows=missed, until=end))
        settle_orders(s, feed, events)
        settle_positions(s, end, bars, feed, events)
        place(s, end, bars, feed, events)
        s['status'] = 'observing'
    gross = fsum(p['mark']*p['qty'] for p in s['positions'].values())
    s['observed_until'] = end
    s['equity'] = s['cash']+gross*(1-FEE)
    s['equity_stress'] = s['equity']-s['cost']-gross*FEE
    s['net'] = s['equity']-5000
    s['peak'] = max(s['peak'], s['equity'])
    s['max_dd'] = max(s['max_dd'], 100*(1-s['equity']/s['peak']))
    for key,delta in (
        ('funding', fsum(e['paid'] for e in events if e['action']=='funding')),
        ('cost', fsum(e['fee'] if e['action']=='fill' else e['cost']-e['position']['amount']*MAKER
                     for e in events if e['action'] in ('fill','exit'))),
        ('realized', fsum(e['net'] for e in events if e['action']=='exit'))):
        if not same(s[key]-state[key],delta):
            raise ValueError('event discrepancy '+key)
    for key,action in [('closed','exit'),('orders','post'),('fills','fill'),('expired','expired')]:
        if s[key]-state[key] != sum(e['action']==action for e in events):
            raise ValueError('event count '+key)
    validate(s)
    return s, events
