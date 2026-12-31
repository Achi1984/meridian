"""Fixed QF41–49 paper diagnostics. No account interfaces."""
import csv, json, hashlib, math
from collections import defaultdict
from exits import boundaries
from collect import ROOT, required, MIN

HERE = ROOT/'qf41'
MODES = ('original','ewma','limit','joint')


def check(p,digest):
    if hashlib.sha256(p.read_bytes()).hexdigest()!=digest:
        raise ValueError(f'changed input {p.name}')


def prices():
    d = {}
    with (HERE/'bars.csv').open() as f:
        for r in csv.DictReader(f):
            k = (r['asset'],int(r['ms']))
            o,h,l,c,v = map(float,(r['open'],r['high'],r['low'],r['close'],r['volume']))
            if (not all(math.isfinite(x) for x in (o,h,l,c,v)) or k in d or v<0
                    or not 0<l<=min(o,c)<=max(o,c)<=h):
                raise ValueError(k)
            d[k] = (o,h,l,c,v)
    if set(d)!=required():
        raise ValueError('incomplete or unexpected minutes')
    check(HERE/'exits.csv','e7ce341c2b15400c69d8d14c4469afc02b696fcc236b3551d0617aae8529c491')
    opens = {m:b[0] for (asset,m),b in d.items() if asset=='ALGO'}
    with (HERE/'exits.csv').open() as f:
        for r in csv.DictReader(f):
            opens[int(r['ms'])] = float(r['open'])
    if any(opens[m]!=price for m,price in boundaries().items()):
        raise ValueError('ALGO exit mismatch')
    return d


def inputs():
    a,b,w = ROOT/'qf31/allocation.csv', ROOT/'ts61/legs.csv', ROOT/'ts61/wld.json'
    check(a,'fce78a614665696a7bae417e027af1e9779cfdebec635071b6de83bcc18c5ef9')
    check(b,'44ff0f0560cb3c30b31c80cadb376924632caf2c260bf86144bd6e83b604c03d')
    check(w,'923cd8e44cfffc1e0f2a42476355ad236ff6ee8a183a4c37f5c5f3e986804519')
    ledger = {r['entry_ms']:r for r in json.loads(w.read_text())['ledger']}
    with b.open() as f:
        legs = {(r['strategy'],int(r['start'])):r for r in csv.DictReader(f) if r['leg']=='entry'}
    with a.open() as f:
        for row in csv.DictReader(f):
            start = int(row['start'])
            leg = legs.pop((row['arm'],start))
            yield dict(arm=row['arm'],asset=row['arm'].split('-')[0],start=start,
                       end=int(row['end']),side=int(leg['side']),fill=float(leg['reference']),
                       net=float(row['net']),ledger=ledger.get(start) if row['arm']=='WLD' else None,
                       sizes={k:float(row[k]) for k in MODES})
    if legs:
        raise ValueError('unmatched entries')


def terminal(t,bars):
    """Last boundary and whether the exit happens inside the last minute."""
    side = t['side']
    mid = t['fill']/(1+side*.0005) if t['asset']=='WLD' else t['fill']
    if not math.isclose(mid,bars[t['asset'],t['start']][0],abs_tol=1e-10):
        raise ValueError('entry mismatch')
    r = t['ledger']
    if not r:
        return t['end'],False
    price = r['exit_fill']/(1-side*.0005)
    net = side*(r['exit_fill']-t['fill'])*100/t['fill']-r['fees']-r['funding_paid']
    at = r['exit_bar_ms']
    if at+30*MIN!=t['end'] or not math.isclose(t['net'],net,abs_tol=1e-9):
        raise ValueError('ledger mismatch')
    if r['reason']=='time':
        if not math.isclose(price,bars['WLD',at][0]):
            raise ValueError('time exit unresolved')
        return at,False
    if r['reason'] not in ('stop','target'):
        raise ValueError('unknown exit')
    up = (side==1)==(r['reason']=='target')
    for m in range(t['start'],t['end'],MIN):
        _,hi,lo,_,vol = bars['WLD',m]
        if (hi>=price if up else lo<=price):
            if m<at or vol==0:
                raise ValueError('contradictory trigger')
            return m+MIN,True
    raise ValueError('no touch')


def path(events):
    peak = dd = open_loss = realized = both_minutes = 0.
    when = worst = None
    for m in sorted(events):
        marks, exits = events[m]
        floating = math.fsum(marks.values())
        if floating < -open_loss:
            open_loss,worst = -floating,m
        if any(k.startswith('ALGO') and v<0 for k,v in marks.items()) and marks.get('WLD',0)<0:
            both_minutes += 1
        realized += math.fsum(exits)
        equity = realized+floating
        peak = max(peak,equity)
        if peak-equity>dd:
            dd,when = peak-equity,m
    return dict(net=realized,close_dd=dd,dd_ms=when,worst_open=open_loss,
                worst_open_ms=worst,both_losing_minutes=both_minutes)


def stress(peak):
    return {str(p):dict(loss=peak*(p/100+.005),
                        buffer=1000-peak*(p/100+.005+.01)) for p in (5,10)}


def replay(ts,bars,mode,mid=False):
    events = defaultdict(lambda: ({},[]))
    legs = []
    for t in ts:
        size = t['sizes'][mode]
        if size<=0:
            continue
        wld = t['asset']=='WLD'
        side = t['side']
        qty = size/t['fill']
        if mid and wld:
            qty *= 1+side*.0005
        exit_at,hit = terminal(t,bars)
        # One synchronized valuation per minute boundary. Exits replace open marks.
        events[exit_at][1].append(t['net']*size/(100 if wld else 1000))
        adverse = 0.
        for m in range(t['start'],exit_at,MIN):
            _,hi,lo,c,v = bars[t['asset'],m]
            last = m+MIN==exit_at
            if last and hit:
                # Unknown sequence of ticks: retain the open and model touch.
                touch = t['ledger']['exit_fill']/(1-side*.0005)
                op = bars[t['asset'],m][0]
                extreme = min(op,touch) if side==1 else max(op,touch)
            else:
                extreme = lo if side==1 else hi
            adverse = max(adverse,-side*qty*(extreme-t['fill']))
            if not last:
                marks = events[m+MIN][0]
                if t['arm'] in marks:
                    raise ValueError('arm overlaps itself')
                marks[t['arm']] = side*qty*(c-t['fill'])
        legs.append(dict(arm=t['arm'],start=t['start'],exit_boundary=exit_at,
                         trigger=hit,adverse=adverse))
    result = path(events)
    peak = max(math.fsum(t['sizes'][mode] for t in ts if t['start']<=a<t['end'])
               for a in {t['start'] for t in ts})
    result.update(peak=peak,stress=stress(peak),zero_buffer_shock=1000/peak-.015,
                  worst_trade={k:max(r['adverse'] for r in legs if r['arm']==k)
                               for k in sorted({r['arm'] for r in legs})})
    return result,legs


def run():
    check(HERE/'bars.csv','c7983ce2d99d28f7280f4ae9942e1454d0b3790c509e9800fc74cfd8ebc279e4')
    bars = prices()
    ts = list(inputs())
    out = dict(candles=len(bars),zero_volume=sum(b[-1]==0 for b in bars.values()),
               scenarios={},mid_control={})
    for k in MODES:
        result,legs = replay(ts,bars,k)
        out['scenarios'][k] = result
        control,_ = replay(ts,bars,k,True)
        out['mid_control'][k] = {f:control[f] for f in ('close_dd','worst_open')}
        if k=='original':
            out['trades'] = legs
    return out


if __name__=='__main__':
    print(json.dumps(run(),allow_nan=False,indent=2))
