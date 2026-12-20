"""Research only. Never import an order client or alter forward accounts."""
from collections import Counter
import math

import maker
import transfer
from attribution import permits
from challengers import falling
from risk import allow
from sweep import BAR, DAY, _signals, run

THROUGH = 'passive_trade_through'
EXPIRE = 'passive_no_through_observed'
CROSS = 'post_only_cross'


def classify(row, at, side, limit, delay=1000):
    """Match the exact order. Reject stale, incomplete and inconsistent evidence."""
    if not row or row.get('status')=='unavailable':
        return 'missing'
    if (row['at'],row['side'],row['limit'])!=(at,side,limit):
        return 'missing'
    arrival=at+delay
    if row.get('delay_ms',1000)!=delay or not max(at,arrival-1000)<=row['book_ms']<=arrival or not 0<row['bid']<row['ask']:
        return 'missing'
    crosses = limit>=row['ask'] if side==1 else limit<=row['bid']
    if crosses:
        return CROSS if row['status']==CROSS else 'missing'
    if row['status']==EXPIRE and 'through_ms' not in row:
        return EXPIRE
    if (row['status']==THROUGH and arrival<row['through_ms']<at+BAR
            and row['through_price']>0 and side*(row['through_price']-limit)<0):
        return THROUGH
    return 'missing'


def gate(book,side,size,entry,distance,factor):
    """LS12 estimates immediate unwind from the visible five levels, no tape."""
    levels = book['bids' if side==1 else 'asks'][:5]
    best = book['bid' if side==1 else 'ask']
    if not levels or levels[0][0]!=best:
        return 'depth',None
    left, value, previous = size,0.,None
    for px,contracts in levels:
        if not (math.isfinite(px) and math.isfinite(contracts) and min(px,contracts)>0
                and (previous is None or side*(previous-px)>0)):
            return 'depth',None
        previous = px
        qty = min(left,contracts*.01)
        value += qty*px
        left -= qty
        if left<=0:
            break
    if left>0:
        return 'depth',None
    spread = book['ask']-book['bid']
    impact = max(0.,side*(best-value/size))
    bps = 9*factor+10000*(spread+impact)/entry
    return ('cost' if distance*10000 < 6*bps*entry else 'pass'),bps


def replay(bars,costs,orders,books,factor,dynamic,*,delay=1000,admit=None,trailing=False):
    """Observed trade-through models a full fill. Stop first, no fill-bar TP."""
    fee,slip,mfee = .0005*factor,.0002*factor,.0002*factor
    cash=peak=mark=day=week=1000.
    dd=0.
    trade=None
    trades,decisions=[],[]
    for b in bars:
        t,o=b['time'],b['open']
        if t%DAY==0:
            day=mark
            if (t//DAY+3)%7==0:
                week=mark
        if trade and t%(32*BAR)==0:
            paid=side*size*o*costs['funding'][t]
            cash-=paid
            trade['funding']+=paid
        if not trade and t in orders and (not trades or trades[-1]['exit_time']<t):
            side,entry,stop=orders[t]
            book=books.get(t)
            verdict=classify(book,t,side,entry,delay)
            decision=dict(at=t,side=side,limit=entry,status=verdict)
            decisions.append(decision)
            distance=side*(entry-stop)
            target=entry+side*2*distance
            stop_fill=stop*(1-side*slip)
            loss=side*(entry-stop_fill)+entry*mfee+stop_fill*fee
            if verdict not in ('missing',CROSS) and min(distance,target,stop,cash)>0:
                size=min(cash*.00499999999999/loss,cash/(entry*(1+mfee)))
                state=dict(equity=cash,day_start=day,week_start=week,peak=peak,
                           open_risk=0.,group_risk={'BTC':0.},stopped=costs.get('stopped',False))
                ok,reason=allow(state,dict(action='entry',group='BTC',risk=size*loss))
                if admit is not None and ok:
                    ok=admit(book,side)
                    reason='imbalance'
                if dynamic and ok:
                    reason,bps=gate(book,side,size,entry,distance,factor)
                    decision.update(cost_bps=bps,gate=reason)
                    ok=reason=='pass'
                if not ok:
                    decision['status']=reason
                elif verdict==THROUGH:
                    before=cash
                    trade=dict(entry_time=t,through_ms=book['through_ms'],signal_time=t-BAR,
                               side=side,entry=entry,size=size,stop=stop,fees=size*entry*mfee,
                               funding=0.,regime='down')
                    cash-=trade['fees']
        if trade:
            worst,best=(b['low'],b['high']) if side==1 else (b['high'],b['low'])
            stopped=side*(worst-stop)<=0
            if stopped or (not trailing and t>trade['entry_time'] and side*(best-target)>=0):
                px=side*min(side*stop,side*o) if stopped and t>trade['entry_time'] else stop if stopped else target
                fill=px*(1-side*slip)
                cash+=size*(side*(fill-entry)-fill*fee)
                trade['fees']+=size*fill*fee
                trade.update(exit_time=t+BAR,net=cash-before,reason='stop' if stopped else 'target')
                trades.append(trade)
                trade=None
        mark=cash
        if trade:
            px=b['close']*(1-side*slip)
            mark+=size*(side*(px-entry)-px*fee)
            # Update after the bar's stop check, effective on the next bar.
            if trailing and side*(b['close']-entry)>=distance:
                stop=side*max(side*stop,side*b['close']-distance)
                trade['last_trail']=stop
        peak=max(peak,mark)
        dd=max(dd,1-mark/peak)
    counts=Counter(x['status'] for x in decisions)
    return dict(variant='LS12' if dynamic else 'LS11',status='missing' if counts['missing'] else 'ok',
                trades=trades,equity=mark,open=int(bool(trade)),drawdown=dd,counts=dict(counts),
                signals=len(orders),busy=len(orders)-len(decisions),attempts=len(decisions),fills=counts[THROUGH],decisions=decisions)


def btc(bars,costs,evidence):
    mask=falling(bars,permits(bars,costs))
    signals={b['time']:s for b,s in zip(bars,_signals(bars,'LS02')) if s}
    orders={}
    for b in bars[:-1]:
        t=b['time']
        if mask.get(t):
            side,extreme=signals[t]
            orders[t+BAR]=(side,maker._limit(b['close'],costs['tick'],side),extreme-side*costs['tick'])
    books={x['at']:x for x in evidence}
    if len(books)!=len(evidence):
        raise ValueError('duplicate evidence')
    for factor in (1,2):
        execution=dict(costs,fee_bps=5*factor,slip_bps=2*factor)
        proxy=maker.run(bars,execution,mask=mask,maker_bps=2*factor)
        yield factor,dict(proxy,variant='LS11-OHLC')
        for dynamic in (False,True):
            yield factor,replay(bars,costs,orders,books,factor,dynamic)
        for side,label in [(1,'Long'),(-1,'Short')]:
            votes={t:ok and signals[t][0]==side for t,ok in mask.items()}
            result=run(bars,'LS06',execution,votes)
            yield factor,dict(result,variant='LS13-'+label)


def refresh(bars,costs,prior):
    """Bound nightly downloads to one missing UTC day. Never replace valid rows."""
    import l2_archive
    mask=falling(bars,permits(bars,costs))
    retained,missing=[],{}
    indexed={x['at']:x for x in prior}
    for b,s in zip(bars[:-1],_signals(bars,'LS02')):
        if not s or not mask.get(b['time']):
            continue
        at=b['time']+BAR
        limit=maker._limit(b['close'],costs['tick'],s[0])
        if classify(indexed.get(at),at,s[0],limit)=='missing':
            missing.setdefault(at-at%DAY,[]).append(dict(at=at,side=s[0],limit=limit))
        else:
            retained.append(indexed[at])
    if missing:
        day=min(missing)
        retained.extend(l2_archive.check_day(day,missing[day])['results'])
    return sorted(retained,key=lambda row:row['at'])
