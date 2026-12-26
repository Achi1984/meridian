"""MQ06. Offline replay. All epoch times in milliseconds."""
from datetime import datetime
import hashlib
import json
from pathlib import Path
from statistics import median
from zoneinfo import ZoneInfo
from math import isfinite

HERE = Path(__file__).resolve().parent
TZ = ZoneInfo("Europe/Vienna")
LIMIT = int(datetime(2027, 1, 1, tzinfo=TZ).timestamp()*1000)
STEP = 1800000
PINS = {
    'overlap.json':'725d5882ee825794ca225b755b03a1e8cc31052e113e277f7e6f97aa2a7837b7',
    'source.json':'0ff9967c0d8a652bfe73b472fae5a755ab2971e9a29a7a529807999c1f04ce6c',
    'forward.json':'139a38de956be7fb254b21e1a37c39bbd09a43aa5f446a761e24ea65c6dcb95e',
}


def gate(*times):
    if datetime.now(TZ).year >= 2027 or any(type(t) != int or not 0 <= t < LIMIT for t in times):
        raise ValueError('locked or invalid timestamp')


def load(name):
    gate()
    data = (HERE/name).read_bytes()
    if hashlib.sha256(data).hexdigest() != PINS[name]:
        raise ValueError('source changed')
    return json.loads(data)


def quote_price(received, side, quotes, expiry, quantity):
    """First complete book update after observation. Base units. No fill guarantee."""
    gate(received, expiry)
    if side not in (-1, 1) or not isfinite(quantity) or quantity <= 0 or expiry <= received:
        raise ValueError('bad order')
    previous = -1
    for ts, bid, ask, bid_qty, ask_qty in quotes:
        gate(ts)
        if ts <= previous or bid >= ask or not all(isfinite(x) and x > 0 for x in (bid,ask,bid_qty,ask_qty)):
            raise ValueError('invalid quote')
        previous = ts
        if ts <= received:
            continue
        if ts >= expiry:
            return None
        px, size = (ask, ask_qty) if side == 1 else (bid, bid_qty)
        return (ts, px) if size >= quantity else None
    return None


def schedule(bars, delay):
    result = {}
    for i in range(48,len(bars)):
        t, _, _, _, c = bars[i]
        gate(t, t+STEP)
        prev = bars[i-48:i]
        side = int(c > max(b[2] for b in prev))-int(c < min(b[3] for b in prev))
        if side:
            due = t + (1+delay)*STEP
            gate(due)
            result[due] = side
    return result


def replay(bars, funding, orders):
    trades = []
    pos = None

    def close(raw, reason):
        nonlocal pos
        start, side, entry, carry = pos
        qty = 100/entry
        fill = raw*(1-side*.0005)
        net = qty*(side*(fill-entry)-.0008*(entry+fill))-carry
        trades.append(dict(entry_ms=start, exit_bar_ms=t, side=side, reason=reason,
                           net=net, funding_paid=carry, entry_fill=entry, exit_fill=fill))
        pos = None

    for t, op, hi, lo, _ in bars:
        gate(t, t+STEP)
        signal = orders.get(t)
        same = pos and signal == pos[1]
        if pos:
            pos[3] += pos[1]*100/pos[2]*funding.get(t,0)
            if pos[1]*(op-stop) <= 0:
                close(op,'gap_stop')
            elif pos[1]*(op-target) >= 0:
                close(target,'target')
            elif signal and not same:
                close(op,'opposing_breakout')
            elif t-pos[0] >= 48*STEP:
                close(op,'time')
        if signal and not same:
            entry = op*(1+signal*.0005)
            stop = entry*(1-signal*.02)
            target = entry*(1+signal*.06)
            pos = [t,signal,entry,0.]
        if pos:
            side = pos[1]
            adverse, favorable = (lo,hi) if side==1 else (hi,lo)
            if side*(adverse-stop)<=0:
                close(stop,'stop')
            elif side*(favorable-target)>=0:
                close(target,'target')
    return trades, pos


def run():
    data, forward = load('source.json'), load('forward.json')
    gate(forward['observed_ms'], forward['next_ms'])
    bars = data['bars']
    if [r[0] for r in bars] != list(range(forward['start_ms']-48*STEP, forward['next_ms'],STEP)):
        raise ValueError('bar sequence')
    funding = {}
    for row in data['settlements']:
        gate(row['ts'])
        funding[row['ts']] = float(row['realizedRate'])*float(row['confirmed1mOpen'])
    ledger = forward['accounts']['baseline']['ledger']
    matched = {}
    minutes = []
    for trade in ledger:
        gate(*(v for k,v in trade.items() if k.endswith('_ms')))
        obs = trade['signal_observed_ms']
        due = (obs//STEP+1)*STEP
        gate(due)
        if due in matched or obs < trade['signal_ms']:
            raise ValueError('ambiguous receipt')
        matched[due] = trade['side']
        minutes.append((obs-trade['entry_ms'])/60000)
    result = dict(confirmed_bars=len(bars), receipt_delay_min=[min(minutes),median(minutes),max(minutes)],
                  late=sum(x>0 for x in minutes), quote_coverage=0, executable_net=None, scenarios={})
    for name, orders in [('original',schedule(bars,0)),('plus_30m',schedule(bars,1)),
                         ('plus_60m',schedule(bars,2)),('matched_next_open',matched)]:
        trades, position = replay(bars[48:],funding,orders)
        if name == 'original':
            if len(orders)!=forward['signals'] or len(trades)!=len(ledger):
                raise ValueError('count differs')
            for new, old in zip(trades,ledger):
                for key,val in new.items():
                    if (abs(val-old[key])>1e-8 if type(val)==float else val!=old[key]):
                        raise ValueError((key,val,old[key]))
        net = sum(r['net'] for r in trades)
        result['scenarios'][name] = dict(signals=len(orders), closed=len(trades), open=bool(position), net=net,
            without_top3=net-sum(sorted((r['net'] for r in trades if r['net']>0),reverse=True)[:3]))
    # Fixed overlap comparison. Full 24h after the delayed opening required.
    small = load('overlap.json')
    quarter = STEP//2
    if [r[0] for r in small] != list(range(forward['start_ms'],small[-1][0]+quarter,quarter)):
        raise ValueError('incomplete overlap')
    for left,right,ref in zip(small[::2],small[1::2],bars[48:]):
        if [left[0],left[1],max(left[2],right[2]),min(left[3],right[3]),right[4]] != ref:
            raise ValueError('OHLC disagreement')
    eligible = [r for r in ledger if (r['signal_observed_ms']//quarter+1)*quarter+48*STEP <= small[-1][0]]
    for mode in ('original','next'):
        subset = {(r['entry_ms'] if mode=='original' else (r['signal_observed_ms']//quarter+1)*quarter):
                  r['side'] for r in eligible}
        if len(subset)!=len(eligible):
            raise ValueError('duplicate order')
        tape,position = replay(small,funding,subset)
        net = sum(r['net'] for r in tape)
        result['scenarios']['overlap_15m_'+mode] = dict(signals=len(subset),closed=len(tape),
            open=bool(position),net=net,
            without_top3=net-sum(sorted((r['net'] for r in tape if r['net']>0),reverse=True)[:3]))
    return result


if __name__ == '__main__':
    print(json.dumps(run(),indent=2))
