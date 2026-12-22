"""Standalone short paper simulation. No exchange order API.

Fully reserve short notional, original V12.108 fee assumptions. Signal-based
480 min deadline. Model stop in entry bar only on post-fill prints. Later
stops use worse of open and trigger. Wall marks and liquidates on bar closes.
"""
from copy import deepcopy
from decimal import Decimal, ROUND_CEILING
from math import fsum, isfinite
from statistics import median

from engine108 import (BAR, FEE, HOLD, MAKER, GRACE, signal, correlated,
                       inspect_book, same)
from gates120 import (init_wall, mark_wall, entry_block, size_cap, funding_gate,
                      load_settlements)

VERSIONS = {'fixed':'V12.115', 'adaptive':'V12.116'}


def initial(start_ms, variant):
    state = dict(version=VERSIONS[variant], variant=variant, side='short',
                 wall=init_wall(), stops=0, role='paper', live=False, mode='maker',
                 minutes=480, initial=1000, start=start_ms, observed_until=0,
                 status='warmup', positions={}, pending={}, cash=1000., free=1000.,
                 equity=1000., net=0., realized=0., cost=0., funding=0.,
                 equity_stress=1000., peak=1000., max_dd=0., closed=0, blocked=0,
                 orders=0, fills=0, partials=0, expired=0, missed=0)
    validate(state)
    return state


def validate(s):
    if (s['variant'] not in VERSIONS or s['version'] != VERSIONS[s['variant']]
            or s['side'] != 'short' or s['role'] != 'paper' or s['live'] is not False
            or s['mode'] != 'maker' or s['minutes'] != 480 or s['initial'] != 1000
            or any(type(s[k]) != int or s[k] < 0 or s[k] % BAR for k in ('start','observed_until'))
            or any(type(s[k]) != int or s[k] < 0 for k in
                   ('stops','closed','blocked','orders','fills','partials','expired','missed'))
            or any(not isfinite(s[k]) for k in ('cash','free','equity','net','realized',
                       'cost','funding','equity_stress','peak','max_dd'))
            or s['cost'] < 0 or s['peak'] < max(1000, s['equity'])
            or s['max_dd'] + 1e-8 < 100*(1-s['equity']/s['peak'])):
        raise ValueError('invalid maker state')
    orders, held, end = s['pending'], s['positions'], s['observed_until']
    if (orders.keys() & held.keys() or len(orders)+len(held) > 3
            or s['fills'] != s['closed']+len(held) or s['partials'] > s['fills']
            or s['orders'] != s['expired']+s['fills']+len(orders)):
        raise ValueError('invalid order counts')
    wall = s['wall']
    if (end >= s['start'] and end and
            (wall['last_ms'] != end or not same(wall['last_equity'], s['equity'])
             or not isfinite(wall['day_start'])
             or type(wall['paused']) != bool or type(wall['halted']) != bool
             or (wall['paused'] and (held or orders)))):
        raise ValueError('inconsistent wall checkpoint')
    if (s['stops'] > s['closed'] or s['wall']['peak'] != s['peak']
            or (s['wall']['halted'] and (held or orders))):
        raise ValueError('invalid risk state')
    for p in (*held.values(), *orders.values()):
        ref = p.get('limit', p.get('entry'))
        if s['variant'] == 'fixed':
            if p['stop'] is not None:
                raise ValueError('unexpected stop')
        elif not (.01 <= p['distance'] <= .08 and same(p['stop'], ref*(1+p['distance']))):
            raise ValueError('missing or incorrect stop')
    reserved = 0.
    for o in orders.values():
        if not (o['signal'] == end >= s['start'] and end <= o['at'] <= end+GRACE
                and o['limit'] > 0 and o['queue'] >= 0 and 0 < o['amount'] <= 200
                and o['lot'] > 0 and o['lots'] >= 1 and same(o['lots']*o['lot']*o['limit'], o['amount'])):
            raise ValueError('invalid virtual order')
        reserved += o['amount']*(1+MAKER)
    cash = 1000+s['realized']
    equity, exit_fee = s['cash'], 0.
    for p in held.values():
        if not (s['start'] <= p['signal'] < end < p['signal']+HOLD
                and p['signal'] < p['at'] < p['signal']+BAR and p['mark'] > 0
                and p['entry'] > 0 and 0 < p['amount'] <= 200
                and same(p['entry']*p['qty'], p['amount'])):
            raise ValueError('invalid maker position')
        cash -= p['amount']*(1+MAKER)+p['funding']
        equity += 2*p['amount']-p['qty']*p['mark']*(1+FEE)
        exit_fee += p['qty']*p['mark']*FEE
    if not (same(cash, s['cash']) and same(cash-reserved, s['free'])
            and same(equity, s['equity']) and same(equity-1000, s['net'])
            and same(equity-s['cost']-exit_fee, s['equity_stress'])):
        raise ValueError('ledger discrepancy')


def short_book(book, close, tick):
    audit = inspect_book(book, close, tick)
    unit = Decimal(str(tick))
    target = Decimal(str(close))*Decimal('1.0005')
    limit = float((target/unit).to_integral_value(rounding=ROUND_CEILING)*unit)
    asks = book['asks']
    audit.update(limit=limit, deepest=asks[-1][0],
                 queue=fsum(q for x,q in asks if x == limit))
    return audit


def distance(b):
    atr = fsum(max(b[i]['high'], b[i-1]['close'])-min(b[i]['low'], b[i-1]['close'])
               for i in range(-14, 0))/14
    return min(.08, max(.01, 2*atr/b[-1]['close']))


def settle_orders(s, feed, events):
    early = {}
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
            if first and o['stop'] is not None and price >= o['stop'] and size:
                early[coin] = (t, price)
                break
            if row['m'] or price < limit or size == 0:
                continue
            if price > limit:
                queue = 0.
            ahead = min(size, queue)
            queue -= ahead
            if size-ahead >= .5*o['lot']:
                first = first or t
                qty = min(wanted, qty+size-ahead)
                if o['stop'] is not None and price >= o['stop']:
                    early[coin] = (t, price)
                    break
                if qty >= wanted and o['stop'] is None:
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
                                    qty=qty, amount=amount, funding=0.,
                                    stop=o['stop'], distance=o['distance'])
        events.append(dict(action='fill', coin=coin, order=o, at=first, qty=qty,
                           partial=lots < o['lots'], amount=amount, fee=fee, last_trade=last[0]))
    return early


def close_short(s, coin, at, mark, reason, events):
    p = s['positions'].pop(coin)
    p['mark'] = mark
    value = p['qty']*mark
    fee = value*FEE
    cost = fee+p['amount']*MAKER
    net = p['amount']-value-cost-p['funding']
    s['cash'] += 2*p['amount']-value-fee
    s['cost'] += fee
    s['realized'] += net
    s['closed'] += 1
    s['stops'] += int(reason == 'stop')
    events.append(dict(action='exit', coin=coin, at=at, position=p,
                       reason=reason, cost=cost, net=net, stress=net-cost))


def settle(s, end, bars, feed, events, early):
    previous = s['observed_until']
    rates = {}
    for c,p in s['positions'].items():
        start = max(previous, p['at'])+1
        until = min(end, p['signal']+HOLD, early.get(c, (end,))[0])
        rates[c] = {}
        for row in feed.funding(c, start, until) if start <= until else ():
            t = row['fundingTime']
            rate, price = float(row['fundingRate']), float(row['markPrice'])
            if not (start <= t <= until and t % BAR == 0 and t not in rates[c]
                    and abs(rate) < 1 and 0 < price < float('inf')):
                raise ValueError('invalid funding')
            rates[c][t] = rate, price
    # Replay every intervening mark for the wall. Never backfill entries.
    for t in range(previous+BAR if rates else end, end+BAR, BAR):
        for c,p in sorted(s['positions'].items()):
            b = bars[c][-1-(end-t)//BAR]
            p['mark'] = b['close']
            if c in early:
                close_short(s, c, *early[c], 'stop', events)
                continue
            if (p['stop'] is not None and t > p['signal']+BAR
                    and b['high'] >= p['stop']):
                close_short(s, c, t-1, max(p['stop'], b['open']), 'stop', events)
                continue
            if t in rates[c]:
                rate, price = rates[c][t]
                paid = -p['qty']*price*rate
                p['funding'] += paid
                s['funding'] += paid
                s['cash'] -= paid
                events.append(dict(action='funding', coin=c, at=t, price=price,
                                   rate=rate, paid=paid))
            if t == p['signal']+HOLD:
                close_short(s, c, t, p['mark'], 'time', events)
        gross = fsum(p['mark']*p['qty'] for p in s['positions'].values())
        reserved = fsum(p['amount'] for p in s['positions'].values())
        s['equity'] = s['cash']+2*reserved-gross*(1+FEE)
        s['peak'] = max(s['peak'], s['equity'])
        s['max_dd'] = max(s['max_dd'], 100*(1-s['equity']/s['peak']))
        reason = mark_wall(s['wall'], t, s['equity'])
        if reason:
            for c,p in sorted(s['positions'].items()):
                close_short(s, c, t, p['mark'], reason, events)
            s['equity'] = s['cash']
            gross = 0.
        s['status'] = reason or 'observing'
        s['equity_stress'] = s['equity']-s['cost']-gross*FEE
        s['net'] = s['equity']-1000


def place(s, end, bars, feed, events, eligible):
    candidates = []
    for c in sorted(set(eligible)):
        b = bars[c]
        ref = median(x['volume'] for x in b[-97:-1])
        if c not in s['positions'] and ref > 0 and signal(b, len(b)):
            candidates.append((-b[-1]['volume']/ref,c))
    s['free'] = s['cash']
    for strength,c in sorted(candidates):
        b = bars[c]
        occupied = s['positions'].keys() | s['pending'].keys()
        audit = dict(coin=c, signal=end, relative_volume=-strength,
                     quote=b[-1]['quote'], day=fsum(x['quote'] for x in b[-96:]))
        settlements = load_settlements(feed, c, end)
        audit['funding_shadow'] = funding_gate('short', end, settlements)
        reason = None
        try:
            tick, lot, minimum = feed.tick(c), feed.lot(c), feed.minimum(c)
            if not (isfinite(lot) and isfinite(minimum) and lot > 0 and minimum > 0):
                raise ValueError('invalid contract')
            audit.update(short_book(feed.book(c), b[-1]['close'], tick))
        except (ValueError, OSError):
            reason = 'book unavailable'
        else:
            reason = entry_block(s['wall'], end, audit['at'], len(occupied), audit['exchange_ms'])
            if reason:
                pass
            elif audit['quote'] < 100000 or audit['day'] < 10000000:
                reason = 'volume'
            elif s['free'] < 10*(1+MAKER):
                reason = 'capacity'
            elif any(correlated(b, bars[d]) for d in occupied):
                reason = 'correlation'
            elif audit['spread_bp'] > 8:
                reason = 'spread'
            elif min(audit['bid_usdt'], audit['ask_usdt']) < 5000:
                reason = 'depth'
            elif audit['limit'] <= audit['bid']:
                reason = 'marketable'
            elif audit['limit'] > audit['deepest']:
                reason = 'queue unknown'
            else:
                dist = distance(b) if s['variant']=='adaptive' else None
                audit.update(distance=dist, stop=audit['limit']*(1+dist) if dist else None)
                cap = min(200., size_cap(s['variant'], s['equity'], s['free'], dist))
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


def advance(state, end, bars, feed, eligible):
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
        early = settle_orders(s, feed, events)
        settle(s, end, bars, feed, events, early)
        place(s, end, bars, feed, events, eligible)
    s['observed_until'] = end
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
