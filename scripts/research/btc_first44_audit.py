"""One fixed diagnostic of missed short entries; no orders or account publication."""
import json
from collections import Counter
from math import fsum
from pathlib import Path

from btc_compound_paper import HOUR, SYMBOL, FEE, SLIP, funding, series, setup, trail
from btc_regime_hybrid import regime

START, END = 1796551200000, 1796709600000
HORIZON = 4


def probe(bars, rates, t, end):
    stop = max(bars[t-2*HOUR][1], bars[t-HOUR][1])
    o = bars[t][0]
    if o >= stop:
        return dict(status='invalidOpenBeyondStop', initialStop=stop)
    entry = o*(1-SLIP)
    loss = stop*(1+SLIP)*(1+FEE) - entry*(1-FEE)
    qty = min(5/loss, 1000/entry)
    funded = 0.
    details = dict(entry=entry, qtyBTC=qty, initialStop=stop, riskAtStopUSDT=loss*qty,
                   fullHorizonAvailable=t+HORIZON*HOUR<=end)
    for u in range(t,min(end,t+HORIZON*HOUR),HOUR):
        opening, high, _, close = bars[u]
        if u>t:
            funded += qty*opening*rates.get(u,0.)
        if high>=stop:
            raw = max(opening,stop)
            status = 'gapStop' if opening>stop else 'stop'
        elif u+HOUR==t+HORIZON*HOUR or u+HOUR==end:
            raw = close
            status = 'timeExit' if u+HOUR==t+HORIZON*HOUR else 'censoredMark'
        else:
            stop = min(stop,trail(bars,u,-1))
            continue
        exit_price = raw*(1+SLIP)
        fee = qty*(entry+exit_price)*FEE
        gross = qty*(entry-exit_price)
        return dict(**details,status=status,exitBar=u,lastStop=stop,exitOrMark=exit_price,
                    grossUSDT=gross, feesUSDT=fee, fundingUSDT=funded, netUSDT=gross-fee+funded)


def outcomes(rows):
    nets = [r['probe']['netUSDT'] for r in rows]
    return dict(count=len(nets),positive=sum(x>0 for x in nets),negative=sum(x<0 for x in nets),
                netSumUSDT=fsum(nets),avgUSDT=fsum(nets)/len(nets) if nets else None)


def audit(bars,rates,start,end):
    anchors = [u for u in range(start,end,HOUR) if u%(8*HOUR)==0]
    if any(u not in rates for u in anchors):
        raise ValueError('missing known eight-hour funding anchor')
    rows = []
    for t in range(start,end,HOUR):
        stop,reason = setup(bars,t,-1)
        aligned = t//(4*HOUR)*(4*HOUR)
        levels = []
        for a,b in ((aligned-24*HOUR,aligned-12*HOUR),(aligned-12*HOUR,aligned)):
            group=[bars[u] for u in range(a,b,HOUR)]
            levels.append([max(c[1] for c in group),min(c[2] for c in group)])
        (old_hi,old_lo),(new_hi,new_lo)=levels
        pull,confirm = bars[t-2*HOUR],bars[t-HOUR]
        rows.append(dict(at=t,regime=regime(bars,t)['direction'],shortSetup=reason,setupStop=stop,
                         lowerHigh=new_hi<old_hi,lowerLow=new_lo<old_lo,previousRange=levels[0],recentRange=levels[1],
                         greenPullback=pull[3]>pull[0],closeBelowPullLow=confirm[3]<pull[2],
                         pullLow=pull[2],confirmationClose=confirm[3], probe=probe(bars,rates,t,end)))
    missed = [r for r in rows if r['setupStop'] is None and r['regime']==-1]
    viable = [r for r in missed if 'netUSDT' in r['probe']]
    complete = [r for r in viable if r['probe']['fullHorizonAvailable']]
    serial = []
    for r in complete:
        if not serial or r['at']>=serial[-1]['probe']['exitBar']+HOUR:
            serial.append(r)
    return dict(start=start,endExclusive=end,regimeCounts=dict(Counter(r['regime'] for r in rows)),
                reasons=dict(Counter(r['shortSetup'] for r in rows)),rows=rows,
                rejectedOpen=sum(r['probe']['status']=='invalidOpenBeyondStop' for r in missed),
                fullHorizonIndependent=outcomes(complete),
                byFirstFailedRule={reason:outcomes([r for r in complete if r['shortSetup']==reason])
                                   for reason in sorted(set(r['shortSetup'] for r in missed))},
                lateWindow=[r for r in viable if not r['probe']['fullHorizonAvailable']],
                earliestNonoverlap=dict(**outcomes(serial),entryBars=[r['at'] for r in serial]))


if __name__=='__main__':
    bars = series(START-720*HOUR,END)
    rates = {t:r for t,r in funding(START,END).items() if START<=t<END}
    result = audit(bars,rates,START,END)
    result.update(symbol=SYMBOL,feePerSide=FEE,slipPerSide=SLIP,horizonHours=HORIZON,
                  counterfactual='Each missing decision independently enters at its hour open only when below the '
                  'two prior hourly highs maximum. Same 0.5% risk on 1,000 USDT, 1x cap and Chandelier as original. '
                  'Exit after 4h or stop. Overlaps excluded separately in earliestNonoverlap. Last partial horizons '
                  'are outside primary stats; censoredMark includes hypothetical liquidation costs. Funding uses '
                  'settled OKX rate times held hour opening notional; prices are candle model, not fills.')
    Path('btc-44-audit.json').write_text(json.dumps(result,indent=2,allow_nan=False))
    Path('btc-44-source.json').write_text(json.dumps(dict(symbol=SYMBOL,ohlc=[[t,*bars[t]] for t in sorted(bars)],
        realizedFundingRates=[[t,r] for t,r in sorted(rates.items())]),allow_nan=False))
