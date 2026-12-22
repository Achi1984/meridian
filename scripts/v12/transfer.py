"""LS14 development only. Archived 15m candles and realized funding, no orders.

Use each instrument's own 24h return and the same LS07 signal mask as BTC.
Current public tick size is a proxy, not historic exchange-rule evidence.
Require a full uniform funding grid. A transition and missing settlements
cannot safely be distinguished from timestamps alone.
"""
import hashlib
import json
import math
import time
from collections import Counter
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from attribution import permits
from challengers import falling
from risk import allow
from sweep import BAR, DAY, _check, _signals, run as sweep_run

HOUR = 4*BAR
MARKETS = ('ETH-USDT-SWAP', 'SOL-USDT-SWAP')


def _get(symbol, endpoint, **params):
    url = 'https://www.okx.com/api/v5/' + endpoint + '?' + urlencode(dict(instId=symbol, **params))
    request = Request(url, headers={'User-Agent':'Meridian-paper/1', 'Accept':'application/json'})
    with urlopen(request, timeout=12) as response:
        payload = json.loads(response.read(2_000_000))
    if payload['code'] != '0' or not isinstance(payload['data'],list) or not payload['data']:
        raise ValueError('missing OKX '+endpoint)
    return payload['data']


def _pages(symbol, endpoint, start, end, stamp, deadline, **params):
    cursor = end
    for _ in range(60):
        if time.monotonic() > deadline:
            raise TimeoutError("market load")
        rows = _get(symbol,endpoint,limit=100,after=cursor,**params)
        oldest = cursor
        for row in rows:
            t = int(row[stamp])
            if t >= cursor:
                raise ValueError('overlapping or stalled OKX pages')
            oldest = min(t,oldest)
            if start <= t:
                yield t,row
        if oldest <= start:
            return
        cursor = oldest
        time.sleep(.35)
    raise ValueError('incomplete OKX pagination')


def _interval(rates,start,end):
    for hours in (8,4,2,1):
        if set(rates) == set(range(start,end,hours*HOUR)):
            return hours
    raise ValueError('incomplete or changing settlement schedule')


def _load(symbol,start,end):
    deadline = time.monotonic()+120
    specs = _get(symbol,'public/instruments',instType='SWAP')
    if len(specs)!=1 or any(specs[0].get(k)!=v for k,v in dict(
            instId=symbol,instType='SWAP',ctType='linear',settleCcy='USDT',state='live').items()):
        raise ValueError('unsupported contract')
    tick = float(specs[0]['tickSz'])
    if not math.isfinite(tick) or tick<=0:
        raise ValueError('invalid price tick')
    rates = {}
    for t,row in _pages(symbol,'public/funding-rate-history',start,end,'fundingTime',deadline):
        rate = float(row['realizedRate'])
        if row['instId']!=symbol or t in rates or not math.isfinite(rate) or abs(rate)>=1:
            raise ValueError('invalid funding')
        rates[t] = rate
    hours = _interval(rates,start,end)
    candles = {}
    for t,row in _pages(symbol,'market/history-candles',start,end,0,deadline,bar='15m'):
        if t in candles or len(row)<9 or row[8]!='1' or t%BAR:
            raise ValueError('invalid candle')
        candles[t] = dict(time=t,open=float(row[1]),high=float(row[2]),low=float(row[3]),
                          close=float(row[4]),volume=float(row[5]))
    if set(candles)!=set(range(start,end,BAR)):
        raise ValueError('incomplete candle history')
    bars = [candles[t] for t in sorted(candles)]
    _check(bars)
    return bars,rates,tick,hours


def _short_cadence(bars,costs,mask,asset):
    """LS07/08 single target with exact sub-8h funding events before entries."""
    fee, slip = costs['fee_bps']/10000, costs['slip_bps']/10000
    cash = peak = mark = day = week = 1000.
    trades, rejected = [], Counter()
    pending = trade = None
    drawdown = 0.
    for i,(b,signal) in enumerate(zip(bars,_signals(bars,'LS02'))):
        t, o = b['time'], b['open']
        if t%DAY == 0:
            day = mark
            if (t//DAY+3)%7 == 0:
                week = mark
        if trade and t in costs['funding']:
            paid = side*size*o*costs['funding'][t]
            cash -= paid
            trade['funding'] += paid
        if pending:
            side, extreme = pending
            pending = None
            stop = extreme-side*costs['tick']
            entry = o*(1+side*slip)
            distance = side*(entry-stop)
            target = entry+side*2*distance
            if stop<=0 or side*(o-stop)<=0 or entry+side*3*distance<=0:
                rejected['gap_or_invalid_stop'] += 1
            elif cash>0:
                stop_fill = stop*(1-side*slip)
                loss = side*(entry-stop_fill)+(entry+stop_fill)*fee
                budget = cash*.00499999999999
                size = min(budget/loss,cash/(entry*(1+fee)))
                state = dict(equity=cash,day_start=day,week_start=week,peak=peak,
                             open_risk=0.,group_risk={asset:0.},stopped=costs.get('stopped',False))
                ok,reason = allow(state,dict(action='entry',group=asset,risk=min(budget,size*loss)))
                if not ok:
                    rejected[reason] += 1
                else:
                    before = cash
                    regime = 'unknown'
                    if i>=97:
                        delta = bars[i-1]['close']/bars[i-97]['close']-1
                        regime = 'up' if delta>.01 else 'down' if delta<-.01 else 'flat'
                    trade = dict(regime=regime,entry_time=t,signal_time=t-BAR,side=side,entry=entry,
                                 stop=stop,fees=size*entry*fee,funding=0.,size=size)
                    cash -= trade['fees']
        if trade:
            worst,best = (b['low'],b['high']) if side==1 else (b['high'],b['low'])
            stopped = side*(worst-stop)<=0
            if stopped or side*(best-target)>=0:
                price = side*min(side*stop,side*o) if stopped else target
                fill = price*(1-side*slip)
                cash += size*(side*(fill-entry)-fill*fee)
                trade['fees'] += size*fill*fee
                trade.update(exit_time=t+BAR,net=cash-before,reason='stop' if stopped else 'target')
                trades.append(trade)
                trade = None
        elif signal:
            if mask[t]:
                pending = signal
            else:
                rejected['veto'] += 1
        mark = cash
        if trade:
            fill = b['close']*(1-side*slip)
            mark += size*(side*(fill-entry)-fill*fee)
        peak = max(peak,mark)
        drawdown = max(drawdown,1-mark/peak)
    return dict(trades=trades,equity=mark,open=int(bool(trade)),drawdown=drawdown,
                rejected=dict(rejected),spot_short_proxy=False)


def run(symbol,start,end,series_out=None):
    if symbol in ('ETH','SOL'):
        symbol += '-USDT-SWAP'
    if (symbol not in MARKETS or type(start)!=int or type(end)!=int or start%DAY
            or end-start!=42*DAY or end>int(time.time()*1000)):
        raise ValueError('expected ETH/SOL and 42 completed UTC days')
    bars,rates,tick,hours = _load(symbol,start,end)
    costs = dict(fee_bps=5,slip_bps=2,tick=tick,funding=rates)
    if series_out is not None:
        series_out[symbol] = (bars,costs)
    mask = permits(bars,costs)
    asset = symbol.split('-')[0]
    results = []
    for name,decisions in [('LS07',mask),('LS14',falling(bars,mask))]:
        for factor in (1,2):
            execution = dict(costs,fee_bps=factor*5,slip_bps=factor*2)
            result = (sweep_run(bars,'LS06',execution,decisions) if hours==8 else
                      _short_cadence(bars,execution,decisions,asset))
            if result['rejected'].get('missing_vote'):
                raise ValueError('incomplete decision mask')
            results.append(dict(result,variant=name+'-'+asset,status='ok',factor=factor))
    encoded = json.dumps([bars,rates,tick],sort_keys=True,allow_nan=False,separators=(',',':'))
    return dict(symbol=symbol,start=start,end=end,tick=tick,funding_hours=hours,
                funding_count=len(rates),data=hashlib.sha256(encoded.encode()).hexdigest(),
                results=results)
