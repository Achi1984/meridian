"""Development only. Preserve the frozen execution engine and baseline accounts."""
import math
from collections import defaultdict
from sweep import _signals, run


def permits(bars, costs):
    """Use only the last confirmed close as entry proxy. Next open is unknown."""
    slip = costs['slip_bps']/10000
    limit = 6 * (costs['slip_bps'] + costs['fee_bps'])/10000
    decisions = {}
    for bar, hit in zip(bars, _signals(bars,'LS02')):
        if hit:
            side, extreme = hit
            stop = extreme - side * costs['tick']
            estimate = bar['close'] * (1+side*slip)
            decisions[bar['time']] = side*(estimate-stop) >= estimate*limit
    return decisions


def attribute(trades, costs):
    """Reconstruct unadjusted notional on identical fills. Includes partial exits."""
    fee = costs['fee_bps']/10000
    slip = costs['slip_bps']/10000
    if not (0 < fee < 1 and 0 <= slip < 1):
        raise ValueError('positive fee and valid slippage required')
    groups = defaultdict(list)
    for t in trades:
        side = t['side']
        entry = t['entry'] * t['size']
        exit_value = t['fees']/fee - entry
        raw_entry = entry/(1+side*slip)
        raw_exit = exit_value/(1-side*slip)
        impact = slip*(raw_entry+raw_exit)
        gross = side*(raw_exit-raw_entry)
        net = gross - impact - t['fees'] - t['funding']
        if not math.isclose(net, t['net'], abs_tol=1e-7):
            raise ValueError('cost reconciliation failed')
        direction = 'long' if side == 1 else 'short'
        width = side*(t['entry']-t['stop'])/t['entry']
        band = 'under42' if width < .0042 else 'atLeast42'
        for key in ('all',direction,band,t['regime'],direction+'_'+t['regime']):
            groups[key].append((gross,t['fees'],impact,t['funding'],net))
    return {k:dict(count=len(items),**dict(zip(('gross','fees','slippage','funding','net'),
                                               map(math.fsum,zip(*items))))) for k,items in groups.items()}


def research(bars, costs):
    baseline = run(bars,'LS02',costs)
    # LS06 has the same signals and execution, with an explicit yes/no mask.
    filtered = run(bars,'LS06',costs,permits(bars,costs))
    if filtered['rejected'].get('missing_vote'):
        raise ValueError('unmatched rule decision')
    filtered.update(variant='LS07',status='ok')
    return dict(control=attribute(baseline['trades'],costs),
                filtered=attribute(filtered['trades'],costs),
                control_equity=baseline['equity'],filtered_equity=filtered['equity'],
                control_open=baseline['open'],filtered_open=filtered['open'],
                delta=filtered['equity']-baseline['equity']), filtered
