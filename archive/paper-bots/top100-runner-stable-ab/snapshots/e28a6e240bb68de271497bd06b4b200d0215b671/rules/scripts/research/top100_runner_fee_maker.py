"""Paper-only passive bid. Require a later full ask cross, never a touch."""
from fractions import Fraction as F
from okx_eea_spot_depth import consume, display, levels, number, Unavailable

TTL = 600000
BUY = F(8, 10000)
SELL = F(10, 10000)


def place(state, decision, event, symbol, spec, book, received, cap):
    # The caller validated the book and instrument with rehearse.
    tick, lot = number(spec['tickSz']), number(spec['lotSz'])
    bids = levels(book['bids'], 'bids', tick, lot)
    price = bids[0][0]
    qty = (100 // (price * lot)) * lot
    sell = (qty * (1-BUY) // lot) * lot
    if sell < number(spec['minSz']):
        raise Unavailable('below_sell_minimum')
    cost = qty * price
    net = consume(bids, sell) * (1-SELL)
    decision['limitQuote'] = dict(limit=display(price), costUSDT=display(cost),
                                  netSaleUSDT=display(net), at=int(book['ts']))
    if (cost-net)*10000 > cost*cap:
        raise Unavailable('round_trip_cost_above_study_limit')
    state['pending'][symbol] = dict(asset=event['id'], eventId=event['eventId'],
        placedAt=received, expiresAt=received+TTL, limit=display(price),
        qty=display(qty), sellBase=display(sell), costUSDT=display(cost))
    decision.update(status='limit_pending', checkedAt=received)


def settle(state, now, fetch, clock):
    pending = state['pending']
    for symbol, order in list(pending.items()):
        decision = state['decisions'][order['eventId']]
        if now > order['expiresAt']:
            decision.update(status='expired', reason='no_confirmed_cross', expiredAt=order['expiresAt'])
            del pending[symbol]
            continue
        try:
            spec, book = fetch(symbol)
            received, at = clock(), int(book['ts'])
            if not (order['placedAt'] < at <= received <= order['expiresAt']
                    and received-at <= 5000):
                raise Unavailable('outside_fill_window')
            if (spec['instId'], spec['instType'], spec['state']) != (symbol, 'SPOT', 'live'):
                raise Unavailable('instrument_unavailable')
            tick, lot = number(spec['tickSz']), number(spec['lotSz'])
            asks = levels(book['asks'], 'asks', tick, lot)
            bids = levels(book['bids'], 'bids', tick, lot)
            price, qty, sell = map(number, (order['limit'], order['qty'], order['sellBase']))
            if price % tick or qty % lot or sell % lot or sell < number(spec['minSz']):
                raise Unavailable('instrument_rules_changed')
            if bids[0][0] >= asks[0][0]:
                raise Unavailable('crossed_book')
            if sum(q for p,q in asks if p < price) < qty:
                continue
            cost = number(order['costUSDT'])
            # Do not cancel a simulated fill retrospectively on poor exit liquidity.
            pos = dict(asset=order['asset'], symbol=symbol, eventId=order['eventId'],
                entryAt=at, costUSDT=order['costUSDT'], sellBase=order['sellBase'],
                stopNetUSDT=display(cost*F('0.97')), peakNetUSDT='0', exitQuoteFailures=[],
                entryQuote=dict(evaluation='paper_full_ask_cross', ordersSent=0,
                    bookTimeMs=at, limit=order['limit'], buyBase=order['qty'],
                    buyFeeBase=display(qty*BUY), feeBpsAssumption='8', exitFeeBps='10'))
            try:
                net = consume(bids, sell)*(1-SELL)
                pos['entryQuote']['netSaleQuote'] = pos['peakNetUSDT'] = display(net)
            except Unavailable:
                pos['lastExitAttempt'] = dict(at=at, reason='insufficient_bid_depth')
            state['positions'][symbol] = pos
            state['cashUSDT'] = display(F(state['cashUSDT'])-cost)
            state['lastFillMs'] = max(at, state.get('lastFillMs', 0))
            decision.update(status='paper_entry', filledAt=at)
            del pending[symbol]
        except (ValueError, KeyError, OSError, IndexError, TypeError) as exc:
            decision['lastCheckError'] = str(exc) if isinstance(exc, Unavailable) else type(exc).__name__
