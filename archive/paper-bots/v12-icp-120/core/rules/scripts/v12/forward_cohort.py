"""Frozen forward observation. Only append complete UTC days after activation."""
from sweep import BAR, DAY, VARIANTS, run, _check


def extend(state, bars, rates, revision, costs):
    _check(bars)
    end = bars[-1]['time'] + BAR
    if end % DAY:
        raise ValueError('incomplete UTC day')
    if not state:
        # First record starts tomorrow at midnight, never at the start of today.
        start = end + DAY
        state = dict(start=start, until=start, revision=revision, costs=costs,
                     bars=[], rates={}, accounts={})
    if revision != state['revision'] or costs != state['costs']:
        raise ValueError('frozen strategy changed')
    if end <= state['until']:
        return state
    if bars[0]['time'] > state['until']:
        raise ValueError('missing forward days')
    next_bars = state['bars']+[b for b in bars if b['time']>=state['until']]
    next_rates = {int(k):v for k,v in state['rates'].items()}
    next_rates.update({t:v for t,v in rates.items() if state['until']<=t<end})
    if set(next_rates) != set(range(state['start'],end,32*BAR)):
        raise ValueError('missing forward funding')
    accounts = {}
    for variant in VARIANTS[:-1]:
        result = run(next_bars,variant,dict(costs,funding=next_rates))
        prior = state['accounts'].get(variant,{}).get('trades',[])
        if result['trades'][:len(prior)] != prior:
            raise ValueError('forward history drift')
        accounts[variant] = result
    return dict(state,until=end,bars=next_bars,rates=next_rates,accounts=accounts)
