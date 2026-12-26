"""Known-rule replay demonstration. Signal F1 only, no financial selection."""
import csv
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import sys

import daily175
from history import guard
from short125 import NAMES, START, END, STEP, DAY, DIGEST

LOOKBACKS = (10,20,40)
FIRST = START+(max(LOOKBACKS)+1)*DAY
RESET = 1767225600000
STOP = END-DAY-STEP


def panel(root):
    guard(END)
    digest = sha256()
    result = {}
    for symbol in NAMES:
        raw = (root/('m193' if symbol=='ETH' else 'm195transfer')/f'{symbol}.json').read_bytes()
        digest.update(raw)
        bars = json.loads(raw)['bars']
        if [b['time'] for b in bars]!=list(range(START,END,STEP)):
            raise ValueError('grid')
        result[symbol] = [(max(b['high'] for b in bars[j:j+96]), bars[j+95]['close'])
                          for j in range(0,len(bars),96)]
    if digest.hexdigest()!=DIGEST:
        raise ValueError('archive mismatch')
    return result


def predict(days,t,lookback):
    guard(t+STEP+DAY)
    if lookback not in LOOKBACKS or t%DAY or not FIRST<=t<STOP:
        raise ValueError('replay bounds')
    day = (t-START)//DAY - 1
    winner = None
    numerator = denominator = Decimal(1)
    for symbol in sorted(days):
        history = days[symbol]
        if len(history)<=day:
            raise ValueError('missing close')
        peak = Decimal(str(max(x[0] for x in history[day-lookback:day])))
        close = Decimal(str(history[day][1]))
        if min(peak,close)<=0:
            raise ValueError('price')
        if close*denominator > peak*numerator:
            winner,numerator,denominator = symbol,close,peak
    return winner


def score(actual,signal):
    hits = len(actual&signal)
    fp,fn = len(signal-actual),len(actual-signal)
    same_time = len({t for t,_ in actual}&{t for t,_ in signal})
    return dict(actual=len(actual), predicted=len(signal), tp=hits, fp=fp, fn=fn,
                same_entry_time=same_time, wrong_symbol=same_time-hits,
                precision=hits/len(signal) if signal else None,
                recall=hits/len(actual) if actual else None,
                f1=2*hits/(2*hits+fp+fn) if actual or signal else None)


def run(root):
    days = panel(root)
    truth = {(entry,symbol) for entry,_,_,_,symbol in daily175.signals(root)[0]}
    out = []
    for period,start,stop in [('2024-25',FIRST,RESET),('2026',RESET,STOP)]:
        decisions = range(start,stop,DAY)
        actual = {(t,s) for t,s in truth if t-STEP in decisions}
        for n in LOOKBACKS:
            guesses = {(t+STEP,s) for t in decisions if (s:=predict(days,t,n))}
            out.append(dict(period=period,lookback=n,days=len(decisions),**score(actual,guesses)))
            if n==20 and guesses!=actual:
                raise ValueError('known-rule replay mismatch')
    return out


if __name__=='__main__':
    rows = run(Path(sys.argv[1]) if len(sys.argv)>1 else Path('/tmp'))
    with Path(__file__).with_name('mimic185.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
