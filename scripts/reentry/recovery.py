"""One fixed overlay registered after diagnosis, before simulation."""
import sys
from diagnose import panels, phase, summary, write
from steps import policy, passive, account


def restore(bars, original):
    goals = original.copy()
    for i in range(203,len(bars)):
        if original[i] == original[i-1] == .25:
            # phase(k) uses closes through k-1. Thus latest signal is from i-2.
            if goals[i-1] == .50 or (phase(bars,i-1)=='recovery'
                                     and phase(bars,i-2)=='recovery'):
                goals[i] = .50
    return goals


def compare(bars, first, end, rate):
    original = policy(bars)
    goals = restore(bars,original)
    panel = bars[first:end]
    rows,updated = summary(bars,first,end,goals,rate)
    _,old = summary(bars,first,end,original,rate)
    active = account(panel,goals[first:end],rate)
    changes = [bars[i][0] for i in range(first,end) if goals[i]!=original[i]
               and goals[i-1]==original[i-1]]
    out = dict(advances=len(changes),dates=' '.join(changes),
               net=updated['net'],dd=updated['dd'],cost=updated['cost'],
               hold=old['hold'],net_change=updated['net']-old['net'],
               dd_change=updated['dd']-old['dd'])
    for mode,key in [('usd','avg_usd'),('weight','avg_pct')]:
        match = passive(panel,rate,active[key],mode)
        out[key] = active[key]
        for metric in ('net','dd'):
            out[mode+'_'+metric] = match[metric] if match else 'NA'
    return rows,out


if __name__ == '__main__':
    totals,ledger = [],[]
    for key,bars,f,e,rate in panels(sys.argv[1]):
        rows,stats = compare(bars,f,e,rate)
        totals.append(dict(**key,**stats))
        ledger.extend(dict(**key,**r) for r in rows)
    write('recovery',totals)
    write('updated_events',ledger)
