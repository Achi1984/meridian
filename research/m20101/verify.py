"""Reconcile M19 price paths, M20.111–113, Claude #2947 and Copilot #2946."""
import sys
from pathlib import Path
import math
import claude114,copilot118,engine,replay
from impact import journal


def check(root,terms,btc,work):
    prices=replay.load_btc(btc)
    peaks={(r['era'],int(r['bp']),r['symbol'],int(r['entry'])):r for r in journal(work/'mfedetail.csv')}
    choices={(r['era'],int(r['bp']),r['symbol'],int(r['entry'])):r for r in journal(work/'decisions.csv')}
    weights={}
    checked=set()
    for case in engine.inputs(terms):
        era,bp,_,long,_=case
        for r in long:
            start,end,_,_,symbol=r
            key=era,bp,symbol,start
            if key not in choices:
                continue
            marks=replay.path_returns(root,era,bp,r)
            peak=max(x for t,x in marks if start<t<end)
            if abs(peak*100-float(peaks[key]['peak_pct']))>1e-7:
                raise ValueError('MFE')
            idx=claude114.exit_index([v for t,v in marks])
            if marks[idx]!=(int(choices[key]['new_end']),float(choices[key]['new_ret'])):
                raise ValueError('Claude')
            checked.add(key)
    for (era,bp,coin,t),row in peaks.items():
        window=replay.btc_window(prices,t)
        w=copilot118.weight(window)
        if w!=replay.weight(window):
            raise ValueError('Copilot')
        weights[era,coin,t]=w
    if set(choices)!=checked or len(checked)!=644 or len(weights)!=430:
        raise ValueError('coverage')
    print(len(checked),'net paths and',len(weights),'distinct entry weights matched')


if __name__=='__main__':
    check(*map(Path,sys.argv[1:]))
