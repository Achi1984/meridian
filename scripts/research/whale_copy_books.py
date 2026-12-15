"""BTC perpetual paper accounts. Input timestamps are exchange/observer epoch milliseconds."""
from math import copysign, isfinite

HOUR = 3_600_000
CASH = 1000.0
ENTRY = 100.0
WALLET_CAP = 200.0
TAKER_FEE = 0.00045
SIGNAL_MAX_AGE = 120_000
QUOTE_MAX_AGE = 30_000


def number(value):
    result = float(value)
    if not isfinite(result):
        raise ValueError('non-finite accounting input')
    return result


def timestamp(value):
    if type(value) is not int or value < 0:
        raise ValueError('invalid millisecond timestamp')
    return value


def new_books():
    return dict(currency='USDT', initialCash=CASH, takerFee=TAKER_FEE,
                fundingThrough=None, leaders={}, quote=None,
                accounts={name:dict(balance=CASH, positions={}, cycles=[], fills=[], funding=[],
                                    pendingFunding=[], peak=CASH, maxDrawdownUSDT=0.0)
                          for name in ('direct', 'trend')})


def live_quote(raw, now):
    if raw is None:
        return None
    q = {k:number(raw[k]) for k in ('bid','ask','bidSize','askSize')}
    q['at'] = timestamp(raw['at'])
    if (q['at'] > now or now-q['at'] > QUOTE_MAX_AGE or not 0 < q['bid'] <= q['ask']
            or min(q['bidSize'],q['askSize']) < 0):
        return None
    return q


def position_value(position, quote):
    qty = position['qty']
    if not qty:
        return 0.0
    px = quote['bid' if qty > 0 else 'ask']
    return qty*(px-position['entry']) - abs(qty)*px*TAKER_FEE


def summary(books):
    result = {}
    for name, a in books['accounts'].items():
        quote = books['quote']
        open_positions = [p for p in a['positions'].values() if p['qty']]
        unrealized = sum(position_value(p,quote) for p in open_positions)
        closed = [c for c in a['cycles'] if c['end'] is not None]
        wallet_stats = {}
        for wallet, position in a['positions'].items():
            cycles = [c for c in closed if c['wallet']==wallet]
            closed_net = sum(c['net'] for c in cycles)
            gaps = [lot for lot in a['pendingFunding'] if lot['wallet']==wallet]
            wallet_stats[wallet] = dict(closedPerformanceProvisional=any(
                a['cycles'][lot['cycle']]['end'] is not None for lot in gaps),closed=len(cycles), closedNet=closed_net,
                wins=sum(c['net']>0 for c in cycles),
                closedNetExBest=closed_net-max((max(c['net'],0.) for c in cycles),default=0.),
                openNet=position_value(position,quote),
                missingFunding=len(gaps))
        result[name] = dict(perWallet=wallet_stats,realizedNet=a['balance']-CASH, openNet=unrealized,
                            equity=a['balance']+unrealized, open=len(open_positions), closed=len(closed),
                            fees=sum(t['fee'] for t in a['fills']),
                            funding=sum(x['amount'] for x in a['funding']),
                            fundingVerified=not a['pendingFunding'], missingFunding=len(a['pendingFunding']),
                            markAt=quote['at'] if quote and open_positions else None,
                            maxDrawdownUSDT=a['maxDrawdownUSDT'])
    return result


def apply_funding(books, receipts, through_ms):
    """Charge held BTC at each UTC hour. Keep missing receipts tied to the original lot."""
    through_ms = timestamp(through_ms)
    previous = books['fundingThrough']
    if previous is not None and through_ms < previous:
        raise ValueError('funding cursor regressed')
    rates = {}
    for receipt in receipts:
        at = timestamp(receipt['at'])
        rate = number(receipt['rate'])
        if 'cashPerBTC' in receipt:
            cash = number(receipt['cashPerBTC'])
            if rate*cash > 0 or (rate == 0 and cash != 0):
                raise ValueError('funding cash disagrees with rate')
            source = dict(rate=rate,cashPerBTC=cash)
        else:
            mark = number(receipt['mark'])
            if mark <= 0:
                raise ValueError('invalid funding mark')
            cash = -rate*mark
            source = dict(rate=rate,mark=mark)
        if at % HOUR or at > through_ms or (at in rates and rates[at] != (cash,source)):
            raise ValueError('invalid or conflicting funding receipt')
        rates[at] = cash,source
    for a in books['accounts'].values():
        if previous is not None:
            for at in range((previous//HOUR+1)*HOUR, through_ms+1, HOUR):
                for wallet, p in a['positions'].items():
                    if p['qty']:
                        a['pendingFunding'].append(dict(at=at,wallet=wallet,qty=p['qty'],cycle=p['cycle']))
        pending = []
        for lot in a['pendingFunding']:
            if lot['at'] not in rates:
                pending.append(lot)
                continue
            cash,source = rates[lot['at']]
            amount = lot['qty']*cash
            a['balance'] += amount
            a['cycles'][lot['cycle']]['net'] += amount
            a['funding'].append(dict(**lot,**source,amount=amount))
        a['pendingFunding'] = pending
    books['fundingThrough'] = through_ms


def change(before, after):
    if before == after:
        return 'hold'
    if not before:
        return 'open'
    if not after:
        return 'close'
    if before*after < 0:
        return 'flip'
    return 'add' if abs(after)>abs(before) else 'reduce'


def fill(a,wallet,p,target,q,now,reason):
    """All-or-none at the visible top of book. Caller retries reductions if depth is insufficient."""
    old = p['qty']
    delta = target-old
    if not delta:
        return 'hold'
    if q is None:
        return 'quote_missing'
    buy = delta > 0
    price = q['ask' if buy else 'bid']
    side = 'buy' if buy else 'sell'
    depth = a.setdefault('depth',{})
    if depth.get('at') != q['at']:
        depth.clear()
        depth.update(at=q['at'],buy=0.,sell=0.)
    if abs(delta)+depth[side] > q['askSize' if buy else 'bidSize']+1e-12:
        return 'insufficient_depth'
    closed = min(abs(old),abs(delta)) if old*delta < 0 else 0
    pnl = copysign(closed,old)*(price-p['entry']) if closed else 0.
    fee = abs(delta)*price*TAKER_FEE
    if not old:
        p['cycle'] = len(a['cycles'])
        a['cycles'].append(dict(wallet=wallet,start=now,end=None,net=0.))
    if not closed:
        p['entry'] = (abs(old)*p['entry']+abs(delta)*price)/abs(target)
    a['balance'] += pnl-fee
    a['cycles'][p['cycle']]['net'] += pnl-fee
    if not target:
        a['cycles'][p['cycle']]['end'] = now
        p['entry'] = 0.
    a['fills'].append(dict(at=now,quoteAt=q['at'],wallet=wallet,reason=reason,cycle=p['cycle'],
                           side=side,qty=abs(delta),price=price,fee=fee,realizedGross=pnl))
    p['qty'] = target
    depth[side] += abs(delta)
    return 'filled'


def book_step(a, name, wallet, qty, before, action, q, now, fresh, trend, eligible, continuous):
    p = a['positions'].setdefault(wallet,dict(qty=0.,entry=0.,scale=0.,target=0.,cycle=None))
    outcome = []
    if not continuous or action in ('open','close','flip','initial'):
        p.update(scale=0.,target=0.)
        if p['qty']:
            outcome.append(fill(a,wallet,p,0.,q,now,'close' if continuous else 'gap_exit'))
            if p['qty']:
                return outcome
    increasing = False
    if action=='initial' or not continuous:
        return outcome+['preexisting' if action=='initial' and qty else 'gap' if not continuous else 'flat']
    if action in ('open','flip'):
        if not eligible or not fresh or (name=='trend' and trend != (1 if qty>0 else -1)):
            return outcome+['unqualified' if not eligible else 'delayed' if not fresh else 'trend_unconfirmed']
        if not q:
            return outcome+['quote_missing']
        px = q['ask' if qty>0 else 'bid']
        p['scale'] = ENTRY/(px*abs(qty))
        increasing = True
    elif action=='add' and p['scale'] and p['qty'] and eligible and fresh:
        increasing = True
    elif action=='reduce' and p['scale']:
        p['target'] *= abs(qty/before)
    if increasing:
        if not q:
            return outcome+['quote_missing']
        px = q['ask' if qty>0 else 'bid']
        equity = a['balance']+sum(position_value(pos,q) for pos in a['positions'].values())
        other = sum(abs(pos['qty'])*q['ask'] for addr,pos in a['positions'].items() if addr!=wallet)
        room = max(0.,min(WALLET_CAP,equity-other))
        desired = (abs(p['qty']) + abs(qty-before)*p['scale']) if action=='add' else abs(qty)*p['scale']
        allowed = min(desired,room/(px*(1+TAKER_FEE)))
        p['target'] = copysign(max(abs(p['qty']),allowed),qty)
    if p['qty']!=p['target']:
        outcome.append(fill(a,wallet,p,p['target'],q,now,action))
        if increasing and outcome[-1]!='filled':
            p['target'] = p['qty']
            if not p['qty']:
                p['scale'] = 0.
    elif action in ('open','flip') and not p['qty']:
        p['scale'] = 0.
        outcome.append('capacity')
    return outcome or ['hold']


def observe(books, wallet, sample_at_ms, leader_qty, quote, trend, *, continuous=True,
            event_at=None, eligible=True):
    now = timestamp(sample_at_ms)
    qty = number(leader_qty)
    prev = books['leaders'].get(wallet)
    if prev and now <= prev['at']:
        if now==prev['at'] and qty==prev['qty']:
            return dict(action='duplicate')
        raise ValueError('conflicting or out-of-order wallet sample')
    if trend not in (-1,0,1,None):
        raise ValueError('invalid trend')
    q = live_quote(quote,now)
    if event_at is not None and q and timestamp(event_at) > q['at']:
        q = None
    if q and (not books['quote'] or q['at']>=books['quote']['at']):
        books['quote'] = q
    before = prev['qty'] if prev else None
    action = change(before,qty) if prev else 'initial'
    fresh = (event_at is not None and timestamp(event_at)<=now and now-event_at<=SIGNAL_MAX_AGE and
             q is not None and event_at<=q['at'])
    decisions = {name:book_step(a,name,wallet,qty,before,action,q,now,fresh,trend,eligible,continuous)
                 for name,a in books['accounts'].items()}
    books['leaders'][wallet] = dict(at=now,qty=qty)
    for name,m in summary(books).items():
        a = books['accounts'][name]
        a['peak'] = max(a['peak'],m['equity'])
        a['maxDrawdownUSDT'] = max(a['maxDrawdownUSDT'],a['peak']-m['equity'])
    return dict(wallet=wallet,at=now,eventAt=event_at,quoteAt=q['at'] if q else None,
                action=action,before=before,after=qty,trend=trend,eligible=eligible,
                continuous=continuous,decisions=decisions)
