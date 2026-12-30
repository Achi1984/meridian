"""Path-aware diagnostics of existing compound long fills. No new trading rules."""
from math import fsum, isclose
from statistics import median

from btc_compound_paper import FEE, SLIP, HOUR


def episode(trade, bars, rates, entry_regime):
    first, last = trade['entryBar'], trade['exitBar']
    entry, exit_fill = trade['entry'], trade['exit']
    fees = trade['fees']['compound']
    qty = fees/(FEE*(entry+exit_fill))
    funding_per_btc = 0.
    high_lo = high_hi = low = bars[first][0]
    peak_lo = peak_hi = float('-inf')
    ambiguous = False
    for t in range(first,last+HOUR,HOUR):
        o,h,l,_ = bars[t]
        if t > first:
            funding_per_btc -= o*rates.get(t,0.)
        # For a long the engine applies exit slippage after selecting the raw
        # stop or gap price. A regime exit and a gap exit happen at the open.
        if t == last:
            raw = exit_fill/(1-SLIP)
            low = min(low,o,raw)
            known_high = possible_high = max(o,raw)
            if trade['exitReason'] == 'stop' and not isclose(raw,o,abs_tol=1e-8,rel_tol=0):
                possible_high = h  # high may follow the modeled stop
                ambiguous = h > known_high
        else:
            known_high = possible_high = h
            low = min(low,l)
        high_lo, high_hi = max(high_lo,known_high), max(high_hi,possible_high)
        def marked(price):
            bid = price*(1-SLIP)
            return qty*(bid-entry-FEE*(entry+bid)+funding_per_btc)
        peak_lo = max(peak_lo,marked(known_high))
        peak_hi = max(peak_hi,marked(possible_high))
    net, funding = trade['net']['compound'], trade['funding']['compound']
    gross = qty*(exit_fill-entry)
    if not (isclose(gross-fees+funding,net,abs_tol=1e-8)
            and isclose(qty*funding_per_btc,funding,abs_tol=1e-8)):
        raise ValueError('long attribution differs from recorded compound trade')
    peak_lo, peak_hi = max(net,peak_lo),max(net,peak_hi)
    pre_return = 100*(bars[first-HOUR][3]/bars[first-25*HOUR][3]-1)
    return dict(entryBar=first,exitBar=last,entryRegime=entry_regime,exitReason=trade['exitReason'],
                entry=entry,exit=exit_fill,qtyBTC=qty,pre24hReturnPct=pre_return,
                mfeLowerPct=max(0.,100*(high_lo/entry-1)),mfeUpperPct=max(0.,100*(high_hi/entry-1)),
                maePct=max(0.,100*(1-low/entry)),exitBarOrderAmbiguous=ambiguous,
                grossAfterSlip=gross,fees=fees,modeledFunding=funding,net=net,
                netPeakLower=peak_lo,netPeakUpper=peak_hi,
                givebackLower=peak_lo-net,givebackUpper=peak_hi-net)


def distribution(values):
    if not values:
        return None
    ordered = sorted(values)
    def percentile(p):
        loc = p*(len(ordered)-1)
        lo = int(loc)
        return ordered[lo]+(ordered[min(lo+1,len(ordered)-1)]-ordered[lo])*(loc-lo)
    return dict(q25=percentile(.25),median=median(ordered),q75=percentile(.75))


def results(rows):
    by_drift = {}
    for direction, sign in (('up',1),('flat',0),('down',-1)):
        subset = [r for r in rows if (r['pre24hReturnPct']>0)-(r['pre24hReturnPct']<0)==sign]
        by_drift[direction] = dict(count=len(subset),net=fsum(r['net'] for r in subset))
    return dict(count=len(rows), journal=rows, winners=sum(r['net']>0 for r in rows),
                losers=sum(r['net']<0 for r in rows), ambiguousExitBars=sum(r['exitBarOrderAmbiguous'] for r in rows),
                positivePeakThenLossGuaranteed=sum(r['netPeakLower']>0>r['net'] for r in rows),
                positivePeakThenLossPossible=sum(r['netPeakUpper']>0>r['net'] for r in rows),
                totals={key:fsum(r[key] for r in rows) for key in
                        ('grossAfterSlip','fees','modeledFunding','net','givebackLower','givebackUpper')},
                distribution={key:distribution([r[key] for r in rows]) for key in
                              ('pre24hReturnPct','mfeLowerPct','mfeUpperPct','maePct','givebackLower','givebackUpper')},
                byPreEntryDrift=by_drift)
