"""Frozen offline test of the original hybrid setup's confirmation close."""
from hashlib import sha256
import json
from math import isclose
from pathlib import Path
import sys

from btc_dca_replay import END, FEE, HOUR, SLIP, SPLIT, replay, summarize

LAST = 1793491200000


def confirms(bar, side):
    _, high, low, close = bar
    if high == low:
        return False
    if side == 1:
        return close >= low + .75*(high-low)
    if side == -1:
        return close <= low + .25*(high-low)
    raise ValueError('invalid side')


def key(episode):
    return episode['entryAt'], episode['side']


def records(episodes):
    return [dict(entryAt=p['entryAt'], side=p['side'], exitAt=p['exitAt'],
                 reason=p['exitReason'], starterNotional=p['arms']['single']['starterNotional'],
                 net=p['arms']['single']['totalNet']) for p in episodes]


def paired(bars, original, filtered):
    full = original['episodes']
    standalone = filtered['episodes']
    passed, rejected = [], []
    for p in full:
        selected = confirms(bars[p['entryAt']-HOUR],p['side'])
        (passed if selected else rejected).append(p)
    baseline_keys = {key(p) for p in full}
    filtered_keys = {key(p) for p in standalone}
    additional = [p for p in standalone if key(p) not in baseline_keys]
    displaced = [p for p in passed if key(p) not in filtered_keys]
    by_key = {key(p):p for p in standalone}
    for p in passed:
        other = by_key.get(key(p))
        if other and (other['exitAt'] != p['exitAt'] or other['arms']['single'] != p['arms']['single']):
            raise ValueError('overlapping entries do not reconcile')
    def aggregate(group):
        s = summarize(group,'single')
        return dict(count=len(group),closed=s['closed'],open=s['open'],realized=s['realized'],
                    openNet=s['openNet'],totalNet=s['totalNet'],maxDrawdown=s['maxDrawdown'],
                    excludingTwoBestClosedNet=s['realizedExcludingTwoBest'],
                    winningClosed=sum(p['arms']['single']['totalNet']>0 for p in group if p['exitAt'] is not None))
    groups = {name:aggregate(group) for name,group in [('original',full),('passed',passed),
              ('rejected',rejected),('standalone',standalone),('additional',additional),('displaced',displaced)]}
    total = lambda name: groups[name]['totalNet']
    if not (isclose(total('original'),total('passed')+total('rejected'),abs_tol=1e-8)
            and isclose(total('standalone'),total('passed')+total('additional')-total('displaced'),abs_tol=1e-8)):
        raise ValueError('matched and standalone decomposition failed')
    return dict(groups=groups, netDelta=total('standalone')-total('original'),
                drawdownDifference=groups['standalone']['maxDrawdown']-groups['original']['maxDrawdown'],
                identicalEntryPaths=not additional and not displaced,
                rows={k:records(g) for k,g in [('passed',passed),('rejected',rejected),
                                               ('additional',additional),('displaced',displaced)]})


def main(input_path, output_path):
    raw = Path(input_path).read_bytes()
    source = json.loads(raw)
    bars = {t:tuple(bar) for t,*bar in source['candles']}
    rates = dict(source['funding'])
    if (source['instrument']!='BTC-USDT-SWAP' or len(bars)!=len(source['candles']) or
            len(rates)!=len(source['funding'])):
        raise ValueError('unexpected source instrument or duplicate observations')
    periods = {}
    for year,start,end in [('2025',SPLIT,END),('2026JanOct',END,LAST)]:
        periods[year] = {}
        for case,mult in [('normal',1),('doubleCosts',2)]:
            args = (bars,rates,start,end,FEE*mult,SLIP*mult)
            original = replay(*args)
            filtered = replay(*args,entry_filter=confirms)
            periods[year][case] = paired(bars,original,filtered)
            print(year,case,{k:(v['count'],round(v['totalNet'],4))
                             for k,v in periods[year][case]['groups'].items()})
    result = dict(inputSHA256=sha256(raw).hexdigest(),candles=len(bars),fundingReceipts=len(rates),
                  instrument=source['instrument'],feePerSide=FEE,slipPerSide=SLIP,periods=periods)
    Path(output_path).write_text(json.dumps(result,allow_nan=False,indent=2)+'\n')


if __name__ == '__main__':
    main(*sys.argv[1:])
