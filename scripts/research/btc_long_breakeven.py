"""One fixed close-confirmed +1R exit overlay on identical observed model trades."""
from math import fsum, isclose

from btc_compound_paper import FEE, SLIP, HOUR, setup


def paired_exit(row, bars, rates, initial_stop):
    first, last = row['entryBar'], row['exitBar']
    entry, qty = row['entry'], row['qtyBTC']
    sell_factor = (1-SLIP)*(1-FEE)
    risk = entry*(1+FEE) - initial_stop*sell_factor
    if not risk > 0 or not qty > 0:
        raise ValueError('invalid long initial risk or size')
    funded = 0.
    trigger = floor = None
    for t in range(first,last+HOUR,HOUR):
        if t not in bars:
            raise ValueError('unobserved held hour')
        o, high, low, close = bars[t]
        if t > first:
            if t % (8*HOUR) == 0 and t not in rates:
                raise ValueError('missing eight-hour funding receipt')
            funded -= o * rates.get(t,0.)
        terminal = t == last
        baseline_raw = row['exit']/(1-SLIP) if terminal else None
        if terminal and row['exitReason'] == 'regimeAtOpen':
            raw, reason = o, 'controlRegimeOpen'
        elif floor is not None and low <= floor:
            # Both stops can be touched in the control's terminal bar. For a
            # long the higher active stop acts first; a gap executes at open.
            target = max(floor, baseline_raw) if terminal else floor
            raw = min(o,target)
            if terminal and isclose(raw,baseline_raw,rel_tol=0,abs_tol=1e-8):
                reason = 'controlStop'
            else:
                reason = 'breakEvenGap' if o < target else 'breakEvenStop'
        elif terminal:
            raw, reason = baseline_raw, 'controlStop'
        else:
            # Risk and trigger both include modeled round-trip costs. Only
            # funding already received by this close may influence the floor.
            if floor is None and close*sell_factor-entry*(1+FEE)+funded >= risk:
                trigger = t+HOUR
                floor = (entry*(1+FEE)-funded)/sell_factor
            continue
        exit_fill = raw*(1-SLIP)
        fees = qty*FEE*(entry+exit_fill)
        net = qty*(exit_fill-entry+funded)-fees
        if reason in ('controlStop','controlRegimeOpen'):
            if not isclose(net,row['net'],abs_tol=1e-8,rel_tol=0):
                raise ValueError('control exit cash flows disagree')
            net = row['net']
        if abs(net) < 1e-10:
            net = 0.
        return dict(entryBar=first, entry=entry, qtyBTC=qty, initialStop=initial_stop,
                    riskUSDT=risk*qty, armedAt=trigger, breakEvenRaw=floor,
                    controlExitBar=last, controlExit=row['exit'], controlNet=row['net'],
                    controlFees=row['fees'], controlFunding=row['modeledFunding'],
                    exitBar=t, exit=exit_fill, reason=reason, fees=fees, funding=qty*funded,
                    net=net, difference=net-row['net'])
    raise ValueError('no terminal control observation')


def evaluate(rows, bars, rates):
    pairs = []
    for row in rows:
        stop, _ = setup(bars,row['entryBar'],1)
        if stop is None:
            raise ValueError('original long no longer reproduces')
        pairs.append(paired_exit(row,bars,rates,stop))
    return summarize(pairs)


def summarize(pairs):
    losses = [p for p in pairs if p['controlNet']<0 and p['difference']>1e-8]
    capped = [p for p in pairs if p['controlNet']>0 and p['difference'] < -1e-8]
    return dict(pairs=pairs, count=len(pairs), armed=sum(p['armedAt'] is not None for p in pairs),
                changed=sum(abs(p['difference'])>1e-8 for p in pairs),
                lossesImproved=len(losses), lossesEliminated=sum(p['net']>=0 for p in losses),
                improvedLossDeltaUSDT=fsum(p['difference'] for p in losses),
                winnersCapped=len(capped), cappedWinnerDeltaUSDT=fsum(p['difference'] for p in capped),
                baselineNetUSDT=fsum(p['controlNet'] for p in pairs),
                challengerNetUSDT=fsum(p['net'] for p in pairs),
                differenceUSDT=fsum(p['difference'] for p in pairs),
                baselineFeesUSDT=fsum(p['controlFees'] for p in pairs),
                challengerFeesUSDT=fsum(p['fees'] for p in pairs),
                baselineFundingUSDT=fsum(p['controlFunding'] for p in pairs),
                challengerFundingUSDT=fsum(p['funding'] for p in pairs))
