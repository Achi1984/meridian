"""Public OKX observation. Independent shadow, never an original V12.103 receipt."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import gzip
import hashlib
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from maker134.study import shadow, unique
from engine108 import advance, initial, inspect_book, validate, BAR, HOLD, MAKER
from feed108 import OKX, HOUR, require
from launch108 import COINS

VERSION = 'V12.136'
SOURCE = 'independent_shadow'
PROXY = 'settlement_minute_open_proxy'
DAY = 24 * HOUR


def encode(obj):
    return json.dumps(obj, sort_keys=True, allow_nan=False, separators=(',', ':')).encode()


def digest(obj):
    return hashlib.sha256(encode(obj)).hexdigest()


class Recorder:
    """Intercept the decision book on our own independent engine run only."""
    def __init__(self, feed, bars, pause):
        self.feed, self.bars, self.pause = feed, bars, pause
        self.books, self.placements = {}, {}
        self.trades_seen, self.funding_seen = {}, {}

    def trades(self, coin, start, end):
        rows = self.feed.trades(coin, start, end)
        self.trades_seen[coin] = dict(start_ms=start,end_ms=end,rows=rows)
        return rows

    def funding(self, coin, start, end):
        rows = self.feed.funding(coin, start, end)
        self.funding_seen[coin] = dict(start_ms=start,end_ms=end,rows=rows,mark_basis=PROXY)
        return rows

    def __getattr__(self, key):
        return getattr(self.feed, key)

    def book(self, coin):
        book = self.feed.book(coin)
        self.books[coin] = book
        audit = inspect_book(book, self.bars[coin][-1]['close'], self.tick(coin))
        if audit['limit'] >= audit['ask']:
            # A failure here must not change the first decision.
            try:
                self.pause(max(0, (book['time']+1150-self.now())/1000))
                self.placements[coin] = self.feed.book(coin)
            except (OSError, ValueError):
                pass
        return book


def panel(feed, end, state):
    available = feed.instruments()
    symbols = [c for c in COINS if c in available]
    required = set(state['positions']) | set(state['pending'])
    require(required <= set(symbols), 'missing held market')
    def read(c):
        count = max(97, (end-state['observed_until'])//BAR) if c in required else 97
        try:
            return c, feed.bars(c, end, count)
        except (ValueError, OSError):
            if c in required:
                raise
            return c, None
    with ThreadPoolExecutor(4) as pool:
        bars = {c: rows for c, rows in pool.map(read, symbols) if rows}
    require(len(bars) >= max(25, .90*len(symbols)), 'insufficient panel')
    return bars, dict(available=sorted(bars), incomplete=sorted(set(symbols)-bars.keys()),
                      unavailable=sorted(set(COINS)-set(symbols)))


def ordered(a, b):
    return all(type(x.get('seqId')) is int for x in (a,b)) and 0 <= a['seqId'] < b['seqId']


def decisions(engine, end, bars, feed, pause, evidence):
    rec = Recorder(feed, bars, pause)
    updated, events = advance(engine, end, bars, rec)
    evidence.update(before=engine, bars=bars, events=events, books=rec.books,
                    placements=rec.placements, trades=rec.trades_seen, funding=rec.funding_seen,
                    contracts={c:feed._contract(c) for c in rec.books})
    free, occupied = updated['cash'], len(updated['positions'])
    rows = []
    uncertain = False
    for e in events:
        if e['action']=='post':
            free -= e['amount']*(1+MAKER)
            occupied += 1
        if e['action']!='blocked':
            continue
        c = e['coin']
        row = dict(coin=c, signal=end, reason=e['reason'], status='blocked_other',
                   net_usdt=None, stress_usdt=None, source=SOURCE)
        rows.append(row)
        uncertain |= e['reason']=='book unavailable'
        if e['reason']!='marketable':
            continue
        spec = feed._contract(c)
        packet = dict(event=e, decision_book=rec.books[c], contract=spec,
                      signal_close=bars[c][-1]['close'], placement_book=rec.placements.get(c),
                      sizing=dict(instId=spec['instId'], at=e['at'], free_usdt=free,
                                  occupied=occupied, correlation_pass=True))
        row.update(status='unknown', decision_sha256=digest(packet))
        verdict = shadow(packet)
        if uncertain:
            row['detail'] = 'earlier candidate unverified'
        elif 'placement_ms' not in verdict:
            row['detail'] = verdict['reason']
        elif not ordered(packet['decision_book'], packet['placement_book']):
            row['detail'] = 'unverified placement sequence'
        else:
            row.update(status='waiting_tape', decision=packet)
    evidence['decisions'] = deepcopy(rows)
    return updated, rows


def funding(feed, coin, start, end):
    """Observe *both* bracketing realized settlements. Never extrapolate a grid."""
    contract = feed._contract(coin)
    inst = contract['instId']
    history = feed._get('public/funding-rate-history', instId=inst, limit=100)
    require(history and all(r['instId']==inst for r in history), 'funding identity')
    times = [int(r['fundingTime']) for r in history]
    require(all(a>b for a,b in zip(times,times[1:])), 'funding order')
    require(times[0]>end and times[-1]<start and times[0]<=feed.now(), 'funding brackets pending')
    prev = max(t for t in times if t<start)
    nxt = min(t for t in times if t>end)
    window = [r for r in reversed(history) if prev<=int(r['fundingTime'])<=nxt]
    step = int(window[1]['fundingTime'])-prev
    require(step in (HOUR,2*HOUR,4*HOUR,6*HOUR,8*HOUR)
            and [int(r['fundingTime']) for r in window]==list(range(prev,nxt+1,step)),
            'funding cadence change')
    rows = feed.funding(coin, start, end)
    require([(r['fundingTime'],r['fundingRate']) for r in rows] ==
            [(int(r['fundingTime']),float(r['realizedRate'])) for r in window[1:-1]],
            'funding mismatch')
    return dict(instId=inst, ctVal=contract['ctVal'], start_ms=start, end_ms=end,
                previous_due_ms=prev, next_due_ms=nxt, interval_ms=step, complete=True,
                settlements=rows, observed_grid=window, mark_basis=PROXY)


def finish(row, status, detail):
    row.update(status=status, detail=detail)
    row.pop('decision', None)
    row.pop('exit_book', None)


def contract_ok(row, feed):
    # Invalidating the pending candidate is permanent, even if OKX later reverts.
    try:
        if feed._contract(row['coin']) == row['decision']['contract']:
            return True
        reason = 'contract changed'
    except (OSError,ValueError,KeyError,TypeError):
        reason = 'contract unavailable'
    finish(row,'filled_unvalued' if 'first_fill_ms' in row else 'unknown',reason)
    return False


def exits(rows, feed, evidence):
    # This must precede all slow panel and history downloads.
    for row in rows:
        if 'decision' not in row or not contract_ok(row,feed) or 'exit_book' in row:
            continue
        horizon = row['signal']+HOLD
        now = feed.now()
        if now<horizon:
            continue
        if now>horizon+30000:
            finish(row,'filled_unvalued' if 'first_fill_ms' in row else 'unknown','exit window missed')
            continue
        try:
            book = feed.book(row['coin'])
            contract = row['decision']['contract']
            require(book['instId']==contract['instId'] and book['ctVal']==contract['ctVal'],
                    'exit contract mismatch')
            evidence.append(dict(coin=row['coin'], signal=row['signal'], exit_book=book))
            require(horizon<=book['T']<=book['time']<=horizon+30000
                    and ordered(row['decision']['placement_book'],book), 'exit time or sequence')
            row['exit_book'] = book
        except (OSError,ValueError,KeyError,TypeError):
            finish(row,'filled_unvalued' if 'first_fill_ms' in row else 'unknown','exit unavailable')


def settle(row, feed, evidence):
    end = row['signal']+BAR
    if 'decision' not in row or feed.now()<=end:
        return
    if feed.now()>row['signal']+HOLD+DAY:
        finish(row,'filled_unvalued' if 'first_fill_ms' in row else 'unknown','evidence timeout')
        return
    if 'first_fill_ms' in row and 'exit_book' not in row:
        return
    packet = dict(row['decision'])
    c, spec = row['coin'], packet['contract']
    require(digest(packet)==row['decision_sha256'], 'decision changed')
    if not contract_ok(row,feed):
        return
    if 'first_fill_ms' in row:
        packet['exit_book'] = row['exit_book']
        packet['funding'] = funding(feed,c,row['first_fill_ms'],row['exit_book']['time'])
    start = packet['placement_book']['time']+1
    tape = dict(instId=spec['instId'], ctVal=spec['ctVal'], start_ms=start, end_ms=end-1,
                complete=True, trades=feed.trades(c,start,end-1))
    signature = digest(tape)
    require(row.get('tape_sha256',signature)==signature,'entry tape changed')
    row['tape_sha256'] = signature
    packet['entry_tape'] = tape
    verdict = shadow(packet)
    evidence.append(dict(packet=packet, comparison=verdict))
    if verdict['status']=='filled_unvalued' and 'funding' not in packet:
        row.update(first_fill_ms=verdict['first_fill_ms'], status='waiting_exit', detail='modeled fill')
        return
    if verdict['status'] in ('no_fill','closed_modeled'):
        row.update(net_usdt=verdict['alternative_net_usdt'], stress_usdt=verdict['stress_net_usdt'])
        if verdict['status']=='closed_modeled':
            row.update(fees_usdt=verdict['fees_usdt'], funding_paid_usdt=verdict['funding_paid_usdt'],
                       funding_mark=PROXY, entry_notional_usdt=verdict['entry_notional_usdt'],
                       exit_notional_usdt=verdict['exit_notional_usdt'], exit_ms=packet['exit_book']['time'])
    finish(row,verdict['status'],verdict['reason'])


def observe(previous, feed, pause=time.sleep):
    state = deepcopy(previous)
    if state is not None:
        require(state['version']==VERSION and state['source']==SOURCE, 'wrong observer')
        validate(state['engine'])
        require(state['observed_until']==state['engine']['observed_until'], 'cutoff mismatch')
    now = feed.now()
    # Arriving up to three minutes early is preferable to missing the 30s exit.
    gap = (-now)%BAR
    if 0<gap<=180000:
        pause((gap+1000)/1000)
    elif now%BAR<1000:
        pause((1000-now%BAR)/1000)
    end = feed.now()//BAR*BAR
    evidence = dict(source=SOURCE, end=end, exits=[], settlements=[])
    if state is None:
        state = dict(version=VERSION, source=SOURCE, engine=initial(end), rows=[], observed_until=0)
    require(end>=state['observed_until'], 'regressive cutoff')
    rows = state['rows']
    exits(rows,feed,evidence['exits'])
    if end>state['observed_until']:
        pause(max(0,(end+30000-feed.now())/1000))
        try:
            bars, coverage = panel(feed,end,state['engine'])
            engine, new = decisions(state['engine'],end,bars,feed,pause,evidence)
        except (OSError,ValueError,KeyError,TypeError,IndexError) as err:
            if previous is None:
                raise
            # A confirmed exit must survive an unrelated failure to open a new window.
            state['panel_error'] = evidence['panel_error'] = type(err).__name__+': '+str(err)[:160]
        else:
            rows.extend(new)
            state.update(engine=engine, coverage=coverage, missed=engine['missed'], observed_until=end)
            state.pop('panel_error',None)
    for row in rows:
        try:
            settle(row,feed,evidence['settlements'])
        except (OSError,ValueError,KeyError,TypeError,IndexError) as err:
            row['detail'] = str(err)[:160]
    state['rows'] = [r for r in rows if r['signal']>=end-90*DAY]
    state['evidence_sha256'] = digest(evidence)
    return state,evidence


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--state', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    prior = json.loads(args.state.read_bytes(),object_pairs_hook=unique) if args.state.exists() else None
    state,evidence = observe(prior, OKX())
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.with_name('maker136-evidence.json.gz').write_bytes(gzip.compress(encode(evidence),mtime=0))
    args.out.write_bytes(encode(state)+b'\n')
    print(VERSION, SOURCE, state['observed_until'], 'rows', len(state['rows']))


if __name__=='__main__':
    main()
