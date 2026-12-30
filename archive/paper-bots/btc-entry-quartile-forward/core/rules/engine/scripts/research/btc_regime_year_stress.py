"""Frozen full calendar-year 2024 independent stress for the BTC regime policy."""
import csv
from datetime import datetime, timezone, timedelta
from hashlib import sha256
import io
import json
from math import isfinite, isclose
import sys
from urllib.parse import urlparse
from urllib.request import Request, urlopen
from zipfile import ZipFile

from btc_long_breakeven import evaluate as breakeven
from btc_long_attribution import episode, results as long_results
from btc_compound_paper import SYMBOL, FEE, SLIP, HOUR, read, series, setup
from btc_regime_hybrid import DAY, POLICIES, advance, ledger, regime, summary

START = 1704067200000  # 2024-01-01 UTC
END = 1735689600000    # 2025-01-01 UTC
WARMUP = 30*DAY
NAMES = {-1: 'bear', 0: 'neutral', 1: 'bull'}


def archive_rows(payload):
    with ZipFile(io.BytesIO(payload)) as archive:
        members = [n for n in archive.namelist() if n.lower().endswith('.csv')]
        if len(members) != 1:
            raise ValueError('expected one funding CSV')
        rows = list(csv.DictReader(io.StringIO(archive.read(members[0]).decode('utf-8-sig'))))
    for row in rows:
        if set(row) != {'instrument_name', 'funding_rate', 'funding_time'} or row['instrument_name'] != SYMBOL:
            raise ValueError('unexpected funding schema or instrument')
        raw = int(row['funding_time'])
        t = round(raw/HOUR)*HOUR
        rate = float(row['funding_rate'])
        if abs(t-raw)>1000 or not isfinite(rate):
            raise ValueError('invalid funding event')
        yield t, rate


def funding_month(ym):
    stamp = datetime.strptime(ym, '%Y-%m').replace(tzinfo=timezone(timedelta(hours=8)))
    ms = int(stamp.timestamp()*1000)
    response = read('public/market-data-history', module=3, instType='SWAP',
                    dateAggrType='monthly', begin=ms, end=ms, instFamilyList='BTC-USDT')
    name = f'{SYMBOL}-fundingrates-{ym}.zip'
    files = [g for x in response for d in x['details'] for g in d['groupDetails']
             if g.get('filename') == name]
    if len(files) != 1:
        raise ValueError('missing or ambiguous OKX archive '+name)
    url = files[0]['url']
    parsed = urlparse(url)
    if parsed.scheme != 'https' or not parsed.hostname:
        raise ValueError('invalid OKX archive URL')
    with urlopen(Request(url, headers={'User-Agent':'Meridian-research/1'}), timeout=30) as resp:
        body = resp.read()
    return body, dict(name=name, url=url, sha256=sha256(body).hexdigest())


def funding_year(month_reader=funding_month):
    rates, sources = {}, []
    months = [f'2024-{m:02}' for m in range(1,13)]
    # Include the following UTC+8 archive if the final UTC settlement is absent.
    for ym in [*months, '2025-01']:
        if ym=='2025-01' and END-8*HOUR in rates:
            break
        payload, receipt = month_reader(ym)
        sources.append(receipt)
        for t, rate in archive_rows(payload):
            if START <= t < END:
                if t in rates and rates[t] != rate:
                    raise ValueError('conflicting funding events')
                rates[t] = rate
    missing = set(range(START,END,8*HOUR)) - rates.keys()
    if missing:
        raise ValueError(f'{len(missing)} historical eight-hour settlements missing')
    return rates, sources


def run(bars, rates, start=START, end=END):
    books = {k:ledger() for k in POLICIES}
    counts = dict.fromkeys(NAMES.values(),0)
    buckets = {k:{name:dict(markedNetUSDT=0., maxWithinRunDrawdown=0.) for name in counts}
               for k in POLICIES}
    last, peaks = None, {}
    for t in range(start,end,HOUR):
        side = regime(bars,t)['direction']
        name = NAMES[side]
        counts[name] += 1
        signals = [s for s in (1,-1) if setup(bars,t,s)[0] is not None]
        for k,book in books.items():
            prev = book['compound']['equity']
            if side != last:
                peaks[k] = prev
            advance(book,k,bars,t,side,rates.get(t,0.),signals)
            current = book['compound']['equity']
            peaks[k] = max(peaks[k],current)
            group = buckets[k][name]
            group['markedNetUSDT'] += current-prev
            group['maxWithinRunDrawdown'] = max(group['maxWithinRunDrawdown'],1-current/peaks[k])
        last = side
    accounts = {k:summary(v) for k,v in books.items()}
    for k,a in accounts.items():
        a['regimes'] = buckets[k]
        if not isclose(sum(g['markedNetUSDT'] for g in buckets[k].values()),a['equity']-1000,abs_tol=1e-8):
            raise ValueError('regime attribution does not reconcile')
    attribution = {}
    for k in ('hybrid', 'longOnly'):
        rows = [episode(tr, bars, rates, NAMES[regime(bars,tr['entryBar'])['direction']])
                for tr in books[k]['trades'] if tr['side'] == 1]
        attribution[k] = long_results(rows)
    return dict(start=start, endExclusive=end, instrument=SYMBOL, regimes=counts, accounts=accounts,
                longAttribution=attribution,
                hybridLongBreakEven=breakeven(attribution['hybrid']['journal'],bars,rates),
                breakEvenBasis='Same original closed hybrid longs and quantities, no extra trades or '
                               'reinvestment. One initial cost-adjusted stop risk of net gain on an hourly '
                               'close arms a cost/funding-adjusted floor from the next hour. Later funding '
                               'and gap execution may produce losses. Other exits remain active.',
                attributionBasis='Pre-entry return spans 24h through the last completed candle. MFE/MAE '
                                 'use raw OHLC vs modeled entry; extrema on the stop bar are bounded by '
                                 'modeled touch ordering. Peaks are hypothetical net liquidation marks '
                                 'after fees, slip and funding to that hour. Giveback = peak less exit net.')


if __name__ == '__main__':
    bars = series(START-WARMUP,END)
    rates, sources = funding_year()
    result = run(bars,rates)
    result['evidence'] = dict(candles=len(bars),warmupHours=WARMUP//HOUR,hours=(END-START)//HOUR,
                              firstCandle=min(bars),lastCandle=max(bars),
                              candleDigest=sha256(json.dumps(sorted(bars.items()),separators=(',',':')).encode()).hexdigest(),
                              fundingEvents=len(rates),eightHourAnchors=(END-START)//(8*HOUR),
                              fundingArchives=sources, feePerSide=FEE, slipPerSide=SLIP,
                              basis='Public OKX confirmed 1h trade candles. Public settled funding rates applied '
                                    'to hour-open modeled notional. End equity includes marked open positions. '
                                    'Per-regime drawdown resets on each regime change.')
    with open(sys.argv[1],'w') as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
    print(json.dumps({k:v['equity'] for k,v in result['accounts'].items()}))
