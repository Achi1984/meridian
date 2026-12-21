"""V12.134: offline opportunity-paired shadow; no order or state writer.

Input is evidence supplied by an operator from immutable public paper/market
receipts. Completeness flags are attestations, not acquired or verified here.
Only originally marketable-rejected V12.103 LONG candidates are eligible.
"""
import argparse
from decimal import Decimal, InvalidOperation, ROUND_DOWN
import json
from pathlib import Path
import re
import sys

# Reuse the frozen V12.103 constants and orderbook inspection. No engine writes.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'maker108'))
from engine108 import BAR, HOLD, GRACE, MAKER, FEE, inspect_book, same

D = Decimal
MAKER_D, TAKER_D = D(str(MAKER)), D(str(FEE))
HOUR = 3600000
MAX_INPUT = 16 * 1024 * 1024


class EvidenceError(ValueError):
    pass


def need(ok, reason):
    if not ok:
        raise EvidenceError(reason)


def ms(x):
    need(type(x) is int and 0 < x < 10**15, 'invalid time')
    return x


def num(x, *, zero=False, signed=False):
    need(type(x) in (str,int,float), 'invalid number')
    try:
        v = D(str(x))
    except InvalidOperation as exc:
        raise EvidenceError('invalid number') from exc
    need(v.is_finite() and abs(v) <= D('1e15') and
         (signed or (v >= 0 if zero else v > 0)), 'invalid number')
    return v


def prices(book, inst, ct, tick, *, age, close=None):
    need(isinstance(book,dict) and book.get('instId') == inst
         and num(book.get('ctVal')) == ct, 'book identity')
    t, ex = ms(book.get('time')), ms(book.get('T'))
    need(0 <= t-ex <= age, 'book stale')
    for key in ('bids','asks'):
        rows=book.get(key)
        need(isinstance(rows,list) and 0 < len(rows) <= 400, 'book depth unknown')
        for row in rows:
            need(isinstance(row,list) and len(row)==2, 'book level')
            price, size = map(num,row)
            need(price % tick == 0, 'off tick')
    # No conversion of quantities here: feed108 already converts to base units.
    try:
        b = {**book, **{k:[[float(num(p)),float(num(q))] for p,q in book[k]]
                        for k in ('bids','asks')}}
        # Validates ordering and uncrossed market using the existing inspector.
        a = inspect_book(b, b['bids'][0][0] if close is None else float(close), float(tick))
    except (ValueError,TypeError,KeyError,OverflowError) as exc:
        raise EvidenceError('invalid orderbook') from exc
    return book, a


def archive_event(e):
    need(isinstance(e,dict) and e.get('action')=='blocked'
         and e.get('reason') in ('book unavailable','late','volume','capacity','correlation',
                                 'spread','depth','marketable','queue unknown','minimum')
         and isinstance(e.get('coin'),str)
         and re.fullmatch(r'[A-Z0-9]{1,20}',e['coin']), 'invalid block event')
    signal = ms(e.get('signal'))
    need(signal % BAR==0, 'signal alignment')
    return signal, e['coin']+'-USDT-SWAP'


def book_gate(a):
    need(a['spread_bp'] <= 8 and min(a['bid_usdt'],a['ask_usdt']) >= 5000,
         'spread/depth gate')


def tape_fills(tape, inst, ct, start, stop, limit, ahead, wanted, lot, tick):
    """Build conservative lot-rounded fills. Do not infer queue depletion from
    a lower print; use only explicitly observed aggressive-sell quantities."""
    need(isinstance(tape,dict) and tape.get('complete') is True
         and tape.get('instId')==inst and num(tape.get('ctVal'))==ct
         and tape.get('start_ms')==start and tape.get('end_ms')==stop-1,
         'entry tape incomplete or identity mismatch')
    rows=tape.get('trades')
    need(isinstance(rows,list) and len(rows)<=500000, 'invalid trade tape')
    pieces=[]; accumulated=D(0); prev_id=-1; prev_time=start-1
    for r in rows:
        need(isinstance(r,dict), 'invalid trade row')
        t=ms(r.get('T')); ident=r.get('a')
        need(type(ident) is int and ident>prev_id and prev_time<=t
             and start<=t<stop and type(r.get('m')) is bool,
             'trade order or time')
        p,q=num(r.get('p')),num(r.get('q'),zero=True)
        need(p % tick==0, 'trade off tick')
        prev_id,prev_time=ident,t
        # Validate all rows even if desired size already filled.
        if not r['m'] or p>limit or q==0 or accumulated==wanted:
            continue
        consumed=min(q,ahead)
        ahead-=consumed
        quantity=min(wanted-accumulated,q-consumed)
        if quantity>0:
            accumulated+=quantity
            pieces.append((t,quantity))
    # Fill at the point a whole lot is demonstrably accumulated, never earlier.
    result=[]; residual=D(0)
    for t,q in pieces:
        residual+=q
        filled=(residual/lot).to_integral_value(rounding=ROUND_DOWN)*lot
        if filled:
            residual-=filled
            result.append((t,filled))
    return result


def funding_cost(receipt, inst, ct, fills, exit_exchange, exit_time):
    start=fills[0][0]
    need(isinstance(receipt,dict) and receipt.get('complete') is True
         and receipt.get('instId')==inst and num(receipt.get('ctVal'))==ct
         and receipt.get('start_ms')==start and receipt.get('end_ms')==exit_time,
         'funding coverage unknown')
    step=receipt.get('interval_ms'); prev=ms(receipt.get('previous_due_ms'))
    need(type(step) is int and HOUR<=step<=24*HOUR and step%HOUR==0
         and 0<start-prev<step, 'funding cadence unknown')
    need(exit_time-start <= HOLD+30000, 'funding window invalid')
    expected=list(range(prev+step,exit_time+1,step))
    rows=receipt.get('settlements')
    need(isinstance(rows,list) and all(isinstance(r,dict) for r in rows)
         and [r.get('fundingTime') for r in rows]==expected,
         'funding grid incomplete or changed')
    need(receipt.get('next_due_ms')==prev+(len(expected)+1)*step,
         'funding next due mismatch')
    cost=D(0)
    for r in rows:
        t=ms(r['fundingTime'])
        need(t < exit_exchange, 'exit/funding ordering unknown')
        need(not any(at==t for at,_ in fills), 'fill/funding ordering unknown')
        rate=num(r.get('fundingRate'),signed=True)
        need(abs(rate)<1, 'invalid funding rate')
        price=num(r.get('markPrice'))
        cost+=sum((q for at,q in fills if at<t),D(0))*price*rate
    return cost


def exit_value(book, qty):
    remaining=qty; result=D(0)
    for p,q in book['bids']:
        p,q=num(p),num(q)
        use=min(q,remaining)
        result+=p*use
        remaining-=use
        if remaining==0:
            return result
    raise EvidenceError('exit depth insufficient')


def shadow(packet):
    """One opportunity, not a portfolio or optimization. No trading authority."""
    verdict=dict(mode='offline_shadow',status='unknown',baseline_net_usdt=None,
                 alternative_net_usdt=None,stress_net_usdt=None,
                 modeled_fill_qty=None,source='operator_supplied_unverified')
    try:
        need(isinstance(packet,dict), 'invalid packet')
        e=packet.get('event')
        signal,inst=archive_event(e)
        verdict.update(coin=e['coin'],signal_ms=signal,baseline_net_usdt=0.)
        if e['reason']!='marketable':
            return dict(verdict,status='blocked_other',reason=e['reason'],
                        alternative_net_usdt=0.,stress_net_usdt=0.,modeled_fill_qty=0.)
        at,ex=ms(e.get('at')),ms(e.get('exchange_ms'))
        need(signal<=at<=signal+GRACE and 0<=at-ex<=30000,
             'original event stale')
        need(num(e.get('relative_volume'))>=D('1.5') and
             num(e.get('quote'))>=100000 and num(e.get('day'))>=10000000,
             'original volume gate')
        bid,ask,old_limit=map(num,(e.get('bid'),e.get('ask'),e.get('limit')))
        need(bid<ask<=old_limit, 'not a marketable original limit')
        need(num(e.get('spread_bp'),zero=True)<=8 and
             min(num(e.get('bid_usdt')),num(e.get('ask_usdt')))>=5000,
             'original spread/depth gate')
        verdict['candidate_bid_usdt']=float(bid)
        # The old event does not archive queue at the new price or free cash.
        c=packet.get('contract')
        need(isinstance(c,dict) and c.get('instId')==inst, 'contract evidence missing')
        tick,lot,minimum,ct=map(num,(c.get('tick'),c.get('lot'),c.get('minimum'),c.get('ctVal')))
        need(bid % tick==0, 'candidate off tick')
        close=num(packet.get('signal_close'))
        b,original=prices(packet.get('decision_book'),inst,ct,tick,age=30000,close=close)
        need(b['time']==at and b['T']==ex, 'original book time mismatch')
        need(num(b['bids'][0][0])==bid and num(b['asks'][0][0])==ask
             and num(b['bids'][-1][0])==num(e.get('deepest'))
             and (close*D('.9995')//tick)*tick==old_limit
             and num(original['limit'])==old_limit, 'original exact price mismatch')
        for key in ('bid_usdt','ask_usdt','queue','spread_bp'):
            need(same(original[key],float(num(e.get(key),zero=key in ('queue','spread_bp')))),
                 'original audit/book mismatch')
        book_gate(original)
        # Sizing receipt must be captured at the original decision, after any
        # earlier candidates reserved cash. Earlier gates passed according to
        # the original blocked event, but cash/correlation are also explicit.
        s=packet.get('sizing')
        need(isinstance(s,dict) and s.get('instId')==inst and s.get('at')==at
             and s.get('correlation_pass') is True and type(s.get('occupied')) is int
             and 0<=s['occupied']<5, 'original sizing or risk evidence missing')
        free=num(s.get('free_usdt'))
        need(free>=D('10')*(1+MAKER_D), 'original cash gate')
        cap=min(D('1000'),free/(1+MAKER_D))
        wanted=(cap/(bid*lot)).to_integral_value(rounding=ROUND_DOWN)*lot
        need(wanted>=minimum and wanted*bid>=10, 'minimum order gate')
        # Set price from original book only. At modeled 1s latency require a
        # fresh placement book; never chase a later bid or cross its ask.
        placement,pa=prices(packet.get('placement_book'),inst,ct,tick,age=1000)
        t=placement['time']; stop=signal+BAR
        need(at+1000<=t<=at+2000 and placement['T']>=at+1000 and t+1<stop,
             'placement time or expiry')
        book_gate(pa)
        need(bid<num(placement['asks'][0][0]), 'would cross at placement')
        queue=[num(q) for p,q in placement['bids'] if num(p)==bid]
        need(len(queue)==1, 'queue at candidate price unknown')
        verdict.update(alternative_limit_usdt=float(bid),quantity_requested=float(wanted),
                       queue_ahead_base=float(queue[0]),placement_ms=t,expiry_ms=stop)
        fills=tape_fills(packet.get('entry_tape'),inst,ct,t+1,stop,bid,queue[0],wanted,lot,tick)
        qty=sum((q for _,q in fills),D(0))
        verdict.update(modeled_fill_qty=float(qty),partial=0<qty<wanted)
        if qty==0:
            return dict(verdict,status='no_fill',reason='complete tape did not fill',
                        alternative_net_usdt=0.,stress_net_usdt=0.)
        verdict['status']='filled_unvalued'
        verdict['first_fill_ms']=fills[0][0]
        if packet.get('exit_book') is None or packet.get('funding') is None:
            return dict(verdict,reason='complete exit or funding evidence missing')
        horizon=signal+HOLD
        exit_b,_=prices(packet['exit_book'],inst,ct,tick,age=30000)
        exit_time=exit_b['time']
        need(horizon<=exit_b['T']<=exit_time<=horizon+30000,
             'exit not at frozen horizon')
        out=exit_value(exit_b,qty)
        paid=funding_cost(packet['funding'],inst,ct,fills,exit_b['T'],exit_time)
        entry=qty*bid; fee=entry*MAKER_D+out*TAKER_D
        net=out-entry-fee-paid
        return dict(verdict,status='closed_modeled',reason='complete supplied evidence',
                    entry_notional_usdt=float(entry),exit_notional_usdt=float(out),
                    fees_usdt=float(fee),funding_paid_usdt=float(paid),
                    alternative_net_usdt=float(net),stress_net_usdt=float(net-fee))
    except (EvidenceError,ValueError,TypeError,KeyError,OverflowError,InvalidOperation) as exc:
        # A known modeled fill with invalid exit accounting stays unvalued.
        # All other invalid/missing evidence remains UNKNOWN, never no-fill.
        reason=str(exc) if isinstance(exc,EvidenceError) else 'invalid evidence'
        return dict(verdict,reason=reason)


def unique(pairs):
    result={}
    for k,v in pairs:
        need(k not in result,'duplicate JSON key')
        result[k]=v
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('packet',type=Path)
    args=parser.parse_args()
    with args.packet.open('rb') as f:
        raw=f.read(MAX_INPUT+1)
    need(len(raw)<=MAX_INPUT,'packet too large')
    def invalid(_):
        raise EvidenceError('nonfinite JSON')
    data=json.loads(raw,object_pairs_hook=unique,parse_constant=invalid)
    items=data if isinstance(data,list) else [data]
    need(len(items)<=10000,'too many packets')
    print(json.dumps([shadow(p) for p in items],indent=2,allow_nan=False))


if __name__=='__main__':
    main()
