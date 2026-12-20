"""Paired LS07–LS10 trials. No parameter tuning, routing or external orders."""
from math import ceil
import maker
from attribution import permits
from sweep import BAR, DAY, run, _check

NAMES = ('LS07','LS08','LS09','LS10')


def atr_buffers(bars, tick):
    """Wilder ATR14 through the signal close. Round half ATR outward."""
    prev = None
    acc = 0.
    buffers = {}
    for i,b in enumerate(bars):
        hi, lo = b['high'], b['low']
        tr = hi-lo if prev is None else max(hi-lo,abs(hi-prev),abs(lo-prev))
        prev = b['close']
        if i < 14:
            acc += tr / 14
        else:
            acc = (13*acc+tr)/14
        if i >= 13:
            buffers[b['time']] = tick*ceil(acc/(2*tick))
    return buffers


def falling(bars, mask):
    return {b['time']: mask[b['time']] and i>=96 and
            b['close']/bars[i-96]['close']-1 < -.01
            for i,b in enumerate(bars) if b['time'] in mask}


def compare(bars, costs, factor=1):
    _check(bars)
    if factor not in (1,2):
        raise ValueError('unsupported scenario')
    # Admission and ATR estimates are identical under both cost scenarios.
    mask = permits(bars,costs)
    execution = dict(costs,fee_bps=factor*costs['fee_bps'],slip_bps=factor*costs['slip_bps'])
    results = {}
    for name in NAMES:
        if name in ('LS07','LS08'):
            decisions = mask if name=='LS07' else falling(bars,mask)
            result = run(bars,'LS06',execution,decisions)
            if result['rejected'].get('missing_vote'):
                raise ValueError('missing deterministic rule')
        elif name=='LS09':
            result = maker.run(bars,execution,mask=mask,maker_bps=2*factor)
        else:
            result = maker.run(bars,execution,mask=mask,buffers=atr_buffers(bars,costs['tick']))
        results[name] = dict(result,variant=name,status='ok' if bars else 'insufficient_data')
    return results


def observe(previous, source, digest, costs, tomorrow):
    """Replay only new-cohort data from the append-only baseline archive."""
    start = previous.get('start',tomorrow)
    if previous and (previous['digest']!=digest or previous['costs']!=costs):
        raise ValueError('challenger rules changed')
    if source['start']>start or source['until']<previous.get('until',0):
        raise ValueError('incompatible archive')
    bars = [b for b in source['bars'] if b['time']>=start]
    until = max(start,source['until'])
    rates = {int(k):v for k,v in source['rates'].items() if int(k)>=start}
    if ([b['time'] for b in bars]!=list(range(start,until,BAR))
        or set(rates)!=set(range(start,until,32*BAR)) or start%DAY or until%DAY):
        raise ValueError('incomplete challenger data')
    accounts = compare(bars,dict(costs,funding=rates)) if bars else {}
    for name, old in previous.get('accounts',{}).items():
        if accounts[name]['trades'][:len(old['trades'])]!=old['trades']:
            raise ValueError('challenger history drift')
    return dict(start=start,until=until,costs=costs,digest=digest,accounts=accounts)
