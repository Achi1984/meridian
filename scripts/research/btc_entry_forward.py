"""Publish paired, forward-only BTC confirmation quartile paper observations."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import time

from btc_compound_paper import funding, series, read, SYMBOL, FEE, SLIP, HOUR
from btc_dca_replay import CAP, RISK, DAY, replay
from btc_entry_quartile import confirms, paired

VERSION = 'btc-entry-quartile-forward-v1'
ENGINE = 'a4bbe38d2c28fe56760864f7a67b5aff158de9d9'
DURATION = 28*DAY
RULES = dict(engine=ENGINE, instrument=SYMBOL, hours=672, startCashUSDT=1000,
             riskUSDT=RISK, grossCapUSDT=CAP, feePerSide=FEE, slipPerSide=SLIP,
             control='original single', filtered='prior completed close in directional outer quartile, inclusive; flat range rejected')


def now_ms():
    return time.time_ns()//1_000_000


def digest(value):
    return sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def announce(now):
    start = (now//HOUR+1)*HOUR
    terms = dict(version=VERSION, announcedAt=now, start=start,end=start+DURATION,rules=RULES)
    return dict(**terms, announcementDigest=digest(terms), proof=None, phase='announced',
                asOf=now, through=start, coveredHours=0, catchupHours=0,fundingSchedules=[],
                pendingHours=0,accounts=None,comparison=None, episodes=None, candles=[], funding=[],
                batches=[], gaps=[], superseded=[], initialCashUSDT={'original':1000,'quartile':1000},
                basis='Confirmed hourly OHLC paper fills. Funding uses published rates times hour-open notional. '
                      'Eight-hour anchors and observed announced settlements require receipts. Other hours '
                      'without prior schedule coverage are flagged. AsOf is the check time; through is the '
                      'exclusive end of evaluated market data. Catch-up means a candle closed at least '
                      'one hour before observation. Open lots are marked after modeled liquidation costs.')


def validate(s):
    terms = {k:s[k] for k in ('version','announcedAt','start','end','rules')}
    start,end,through = (s[k] for k in ('start','end','through'))
    if (s['version']!=VERSION or s['rules']!=RULES or digest(terms)!=s['announcementDigest']
            or start!=(s['announcedAt']//HOUR+1)*HOUR or end!=start+DURATION
            or not start<=through<=end or through%HOUR or s['coveredHours']!=(through-start)//HOUR):
        raise ValueError('incompatible announcement or cursor')
    proof=s['proof']
    if (proof is None and (through!=start or s['batches'] or s['candles'])) or (
            proof is not None and (not re.fullmatch('[a-f0-9]{40}',proof['commit'])
                or proof['announcementDigest']!=s['announcementDigest']
                or not s['announcedAt']<=proof['observedAt']<start)):
        raise ValueError('invalid publication proof')


def confirm(s, remote, now):
    validate(s)
    if s['proof']:
        return s
    if not re.fullmatch('[a-f0-9]{40}',remote) or now<s['announcedAt']:
        raise ValueError('invalid fetched revision or clock')
    if now>=s['start']:
        replacement=announce(now)
        replacement['superseded'] = s['superseded']+[dict(start=s['start'],digest=s['announcementDigest'],
                                                          observedAt=now,commit=remote)]
        return replacement
    s.update(proof=dict(commit=remote,observedAt=now,announcementDigest=s['announcementDigest']),
             asOf=now,phase='scheduled')
    return s


def account(book, bars, start, end, schedule, rates):
    s=book['summary']['single']
    episodes=book['episodes']
    funding_cash=0.
    unknown=[]
    for p in episodes:
        funding_cash+=p['arms']['single']['starter']['funding']
        last=p['exitAt'] if p['exitAt'] is not None else end-HOUR
        for t in range(p['entryAt']+HOUR,last+1,HOUR):
            if t not in rates and not any(first<=t<due for first,due in schedule):
                unknown.append(t)
    position=episodes[-1] if episodes and episodes[-1]['exitAt'] is None else None
    fees=0.
    for p in episodes:
        arm=p['arms']['single']
        lot=arm['starter']
        # Rearrange the model's net cash flow to recover its modeled liquidation fill.
        liquidation=(arm['totalNet']-lot['funding']+lot['qty']*(p['side']+FEE)*lot['entry']) / (lot['qty']*(p['side']-FEE))
        fees+=FEE*lot['qty']*(lot['entry']+liquidation)
    return dict(equityUSDT=1000+s['totalNet'],realizedNetUSDT=s['realized'],openNetUSDT=s['openNet'],
                maxDrawdown=s['maxDrawdown'],closed=s['closed'],openSide=position['side'] if position else 0,
                closedAndMarkedFeesUSDT=fees,modeledFundingUSDT=funding_cash,
                fundingVerified=not unknown,unverifiedFundingHours=unknown)


def batch(s, target, observed, new_bars, new_rates):
    start,first=s['start'],s['through']
    expected=first if s['candles'] else start-30*DAY
    if sorted(new_bars)!=list(range(expected,target,HOUR)):
        raise ValueError('incomplete new candle coverage')
    rates = dict(s['funding'])
    rates.update({t:v for t,v in new_rates.items() if first<=t<target})
    for _,due in s['fundingSchedules']:
        if first<=due<target and due not in rates:
            raise ValueError(f'missing announced funding receipt at {due}')
    bars = {t:tuple(bar) for t,*bar in s['candles']}
    bars.update(new_bars)
    # The replay enforces reliable OHLC, all 8h funding anchors, finite rates and original shared sizing.
    control=replay(bars,rates,start,target)
    candidate=replay(bars,rates,start,target,entry_filter=confirms)
    comparison=paired(bars,control,candidate)
    window = dict(first=first,through=target,observedAt=observed,
                  catchupHours=sum(observed-(t+HOUR)>=HOUR for t in range(first,target,HOUR)))
    books={'original':control,'quartile':candidate}
    summaries={name:account(book,bars,start,target,s['fundingSchedules'],rates) for name,book in books.items()}
    new_rows=[[t,*bar] for t,bar in sorted(new_bars.items())]
    window['receiptDigest']=digest([new_rows,sorted((t,v) for t,v in rates.items() if first<=t<target)])
    s['candles'].extend(new_rows)
    s['funding']=sorted(rates.items())
    s['batches'].append(window)
    s['catchupHours']+=window['catchupHours']
    s.update(through=target,coveredHours=(target-start)//HOUR,pendingHours=0,accounts=summaries,
             comparison=comparison['groups'],episodes=comparison['rows'],
             phase='final' if target==s['end'] else 'observing')
    if s['gaps'] and s['gaps'][-1].get('recoveredAt') is None:
        s['gaps'][-1]['recoveredAt']=observed


def observe(s,now,*,clock=now_ms,candles=series,settlements=funding,schedule=None):
    validate(s)
    if not s['proof'] or s['phase']=='final':
        return s
    target=min(now//HOUR*HOUR,s['end'])
    s['asOf']=now
    if schedule is not None:
        try:
            q,=schedule()
            observed=clock()
            due=int(q['fundingTime'])
            if q['instId']!=SYMBOL or int(q['ts'])>observed or due%HOUR or due<=observed:
                raise ValueError('invalid funding schedule')
            if not any(previous_due==due for _,previous_due in s['fundingSchedules']):
                s['fundingSchedules'].append([observed,due])
            s.pop('scheduleError',None)
        except (ValueError,TypeError,KeyError,OSError) as exc:
            s['scheduleError']=dict(at=now,error=str(exc)[:240])
    if target<=s['through']:
        return s
    first=s['through']
    try:
        bars=candles(first if s['candles'] else s['start']-30*DAY,target)
        rates=settlements(first,target)
        batch(s,target,clock(),bars,rates)
    except (ValueError,TypeError,KeyError,OSError) as exc:
        s['phase']='blocked'
        s['pendingHours']=(target-first)//HOUR
        if not s['gaps'] or 'recoveredAt' in s['gaps'][-1]:
            s['gaps'].append(dict(first=first,firstObservedAt=now))
        s['gaps'][-1].update(through=target,lastObservedAt=clock(),error=str(exc)[:240])
    return s


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('file',type=Path)
    parser.add_argument('operation',choices=['announce','confirm','observe'])
    parser.add_argument('--remote')
    args=parser.parse_args()
    if args.operation=='announce':
        if args.file.exists():
            raise ValueError('refusing to reset existing announcement')
        s=announce(now_ms())
    else:
        s=json.loads(args.file.read_bytes())
        if args.operation=='confirm':
            s=confirm(s,args.remote or '',now_ms())
        else:
            s=observe(s,now_ms(),schedule=lambda:read('public/funding-rate',instId=SYMBOL))
    args.file.write_text(json.dumps(s,allow_nan=False,separators=(',',':'))+'\n')


if __name__=='__main__':
    main()
