"""Read-only, prospective BTC leader discovery. Dollar metrics use closed BTC cycles only."""
import gzip
import hashlib
import json
import re
import urllib.request
from decimal import Decimal
from itertools import groupby

SEED = '0x5d2822d7cf7f3aeefa3b92826645b5838b75caca'
DAY = 86_400_000
REFRESH = DAY // 4
LOOKBACK = 30 * DAY
POOL = 50
BATCH = 5
PANEL = 5
NETWORK_ERRORS = (OSError, ValueError, KeyError, TypeError, ArithmeticError, EOFError)


def request_json(url, payload=None):
    data = None if payload is None else json.dumps(payload).encode()
    req = urllib.request.Request(url, data=data, headers={
        'Content-Type': 'application/json', 'Accept-Encoding': 'gzip', 'User-Agent': 'Meridian-Paper'})
    with urllib.request.urlopen(req, timeout=15) as response:
        stream = gzip.GzipFile(fileobj=response) if response.headers.get('Content-Encoding') == 'gzip' else response
        body = stream.read(80_000_001)
    if len(body) > 80_000_000:
        raise ValueError('oversized response')
    return json.loads(body)


def number(value):
    result = Decimal(str(value))
    if not result.is_finite():
        raise ValueError('nonfinite number')
    return result


def ranked(board):
    rows = []
    for row in board['leaderboardRows']:
        try:
            address = row['ethAddress'].lower()
            month = dict(row['windowPerformances'])['month']
            pnl, volume = number(month['pnl']), number(month['vlm'])
            if re.fullmatch(r'0x[0-9a-f]{40}', address) and pnl > 0 and volume > 0 and address != SEED:
                rows.append((pnl, address))
        except (ValueError, KeyError, TypeError, ArithmeticError, AttributeError):
            continue
    return list(dict.fromkeys(address for _, address in sorted(rows, reverse=True)))[:POOL]


def load_events(info, kind, address, start, end):
    # Time queries are oldest first. Re-request the last millisecond on full
    # pages so a multi-fill order at the boundary is never silently cut.
    rows = []
    cursor = start
    for _ in range(12):
        payload = dict(type=kind, user=address, startTime=cursor, endTime=end)
        if kind == 'userFillsByTime':
            payload['aggregateByTime'] = False
        page = info(payload)
        if not isinstance(page, list) or any(not cursor <= r['time'] <= end for r in page):
            raise ValueError('invalid time range')
        if len(page) < 500:
            rows.extend(page)
            break
        last = max(r['time'] for r in page)
        if last == cursor:
            raise ValueError('ambiguous dense timestamp')
        rows.extend(r for r in page if r['time'] < last)
        cursor = last
    else:
        raise ValueError('evidence collection budget exceeded')
    return rows


def cycle_metrics(fills, funding, start, end):
    btc = [f for f in fills if f['coin'] == 'BTC']
    btc.sort(key=lambda f: f['time'])
    settlements = []
    for r in funding:
        d = r['delta']
        if d.get('coin') == 'BTC':
            if d.get('type') != 'funding':
                raise ValueError('unrecognized funding receipt')
            settlements.append((r['time'], number(d['usdc'])))
    if len({t for t, _ in settlements}) != len(settlements):
        raise ValueError('duplicate funding receipt')
    ids, order_ids, close_orders = set(), set(), set()
    closing_fills = winning_closes = breaks = 0
    position = episode = None
    cycles = []
    for timestamp, group in groupby(btc, key=lambda x: x['time']):
        if not start <= timestamp <= end:
            raise ValueError('fill outside window')
        # The API returns chronological fills; preserve exchange ordering
        # within a millisecond and verify every signed position transition.
        for f in group:
            before, size = number(f['startPosition']), number(f['sz'])
            if size <= 0 or f['side'] not in ('A','B') or f.get('feeToken') != 'USDC':
                raise ValueError('invalid BTC execution')
            if f['tid'] in ids:
                raise ValueError('duplicate fill')
            if position is not None and before != position:
                breaks += 1
                episode = None
            ids.add(f['tid'])
            order_ids.add(f['oid'])
            delta = size if f['side'] == 'B' else -size
            position = before + delta
            gross, fee = number(f['closedPnl']), number(f['fee'])
            closed = min(abs(before), size) if before * delta < 0 else Decimal(0)
            if closed:
                closing_fills += 1
                winning_closes += int(gross > 0)
                close_orders.add(f['oid'])
            if not before:
                episode = dict(opened=timestamp, side='long' if delta > 0 else 'short', gross=Decimal(0), fee=Decimal(0))
            flip = before * position < 0
            closed_fee = fee * closed / size if flip else fee
            if episode is not None:
                episode['gross'] += gross
                episode['fee'] += closed_fee
                if not position or flip:
                    opened = episode['opened']
                    if any(t in (opened, timestamp) for t,_ in settlements):
                        raise ValueError('ambiguous funding at trade boundary')
                    flow = sum((v for t,v in settlements if opened < t < timestamp), Decimal(0))
                    cycles.append(dict(opened=opened, closed=timestamp, side=episode['side'],
                                       gross=float(episode['gross']), fees=float(episode['fee']),
                                       funding=float(flow), net=float(episode['gross']-episode['fee']+flow)))
                    episode = None
            if flip:
                episode = dict(opened=timestamp, side='long' if position > 0 else 'short',
                               gross=Decimal(0), fee=fee-closed_fee)
    nets = [c['net'] for c in cycles]
    total, peak, drawdown = 0., 0., 0.
    for net in nets:
        total += net
        peak = max(peak, total)
        drawdown = max(drawdown, peak-total)
    gains = sum(max(0,n) for n in nets)
    best = max([0., *nets])
    days = len({c['closed']//DAY for c in cycles})
    return dict(btcFills=len(btc), btcOrders=len(order_ids), closingFills=closing_fills,
                grossWinningClosingFills=winning_closes, closingOrders=len(close_orders),
                completedCycles=len(cycles), profitableCycles=sum(n>0 for n in nets),
                netClosedUSDC=total, grossLossClosedUSDC=sum(min(0,n) for n in nets),
                bestShareOfPositiveNet=best/gains if gains else None, netExBestUSDC=total-best,
                closedEquityDrawdownUSDC=drawdown, distinctClosingDays=days,
                positionDiscontinuities=breaks, eligible=breaks==0 and len(cycles)>=5 and days>=2 and total-best>0 and best<=0.5*gains,
                observedCycles=cycles)


def screen(info, address, now):
    start = now - LOOKBACK
    fills = load_events(info,'userFillsByTime',address,start,now)
    funding = load_events(info,'userFunding',address,start,now)
    metrics = cycle_metrics(fills,funding,start,now)
    evidence = json.dumps([fills,funding],sort_keys=True,separators=(',',':'),allow_nan=False).encode()
    return dict(**metrics, windowStart=start, windowEnd=now, apiReceiptSHA256=hashlib.sha256(evidence).hexdigest(),
                basis='available BTC fills and funding; complete contiguous flat/flip cycles; excludes open PnL')


def discover(state, now_ms, info=None, leaderboard=None):
    """Refresh at most five ranked wallets plus the selected seed per six-hour window."""
    if info is None:
        info = lambda q: request_json('https://api.hyperliquid.xyz/info',q)
    if leaderboard is None:
        leaderboard = lambda: request_json('https://stats-data.hyperliquid.xyz/Mainnet/leaderboard')
    candidates = state.setdefault('candidates',{})
    candidates.setdefault(SEED,dict(firstSeen=now_ms, origin='user_selected', eligible=False, paperEligible=True))
    if now_ms < state.get('nextRefresh',0):
        return list(state['panel'])
    state['nextRefresh'] = now_ms + REFRESH
    try:
        pool = ranked(leaderboard())
        if not pool:
            raise ValueError('no ranked candidates')
        state['pool'] = pool
        state.pop('leaderboardError',None)
    except NETWORK_ERRORS as exc:
        state['leaderboardError'] = dict(at=now_ms,kind=type(exc).__name__)
        pool = state.get('pool',[])
    selection = sorted(pool,key=lambda a:(candidates.get(a,{}).get('attemptedAt',0),pool.index(a)))[:BATCH]
    for address in [SEED,*selection]:
        candidate = candidates.setdefault(address,dict(firstSeen=now_ms,origin='positive_month_pnl_leaderboard'))
        candidate['attemptedAt'] = now_ms
        try:
            ev = screen(info,address,now_ms)
            candidate.update(evidence=ev, eligible=ev['eligible'], screenedAt=now_ms)
            candidate.pop('screenError',None)
        except NETWORK_ERRORS as exc:
            candidate.update(eligible=False, screenError=dict(at=now_ms,kind=type(exc).__name__,reason=str(exc)[:120]))
    for addr,c in candidates.items():
        if now_ms-c.get('screenedAt',0)>3*DAY:
            c['eligible']=False
        c['paperEligible'] = addr == SEED or c['eligible']
    proven = sorted((a for a in candidates if a!=SEED and candidates[a]['eligible']),
                    key=lambda a:(-candidates[a]['evidence']['netExBestUSDC'],a))
    watch = [a for a in selection if a not in proven]
    state['panel'] = [SEED,*(proven+watch)[:PANEL]]
    return list(state['panel'])
