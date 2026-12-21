"""One isolated process per market. No exchange credentials or orders."""
from datetime import datetime, timezone
from importlib.util import module_from_spec, spec_from_file_location
import json
from math import isclose
from pathlib import Path
import sys
import time

from exits import evaluate
from selector import select

# Private module instance. Never change the existing ALGO/ICP engine's globals.
spec = spec_from_file_location('alt_engine', Path(__file__).resolve().parents[1]/'reversal240/paper.py')
engine = module_from_spec(spec)
spec.loader.exec_module(engine)
engine.START = int(datetime(2026,12,21,9,45,tzinfo=timezone.utc).timestamp()*1000)
engine.VERSIONS = {'ENA':'V12.73','ETC':'V12.74','LTC':'V12.74'}
BAR, DAY = engine.BAR, engine.DAY


def advance(old, bars, rates, hours, coin, load_btc):
    if old['role'] != ('paper' if coin=='ENA' else 'forward'):
        raise ValueError('role mismatch')
    state, events = engine.advance(old,bars,rates,hours,coin)
    btc = None
    if events:
        try:
            btc = load_btc()
        except Exception as exc:
            btc_error = type(exc).__name__
    for e in events:
        i = (e['at']-bars[0]['time'])//BAR
        if e['action']=='entry':
            try:
                e['selected'] = select(bars,btc,i) if btc is not None else None
                if btc is None:
                    e['selection_error'] = btc_error
            except Exception as exc:
                e.update(selected=None,selection_error=type(exc).__name__)
            if state['position'] and state['position']['at']==e['at']:
                state['position']['selected'] = e['selected']
            continue
        if 'selected' not in e:
            e['selected'] = next(x['selected'] for x in events
                                 if x['action']=='entry' and x['at']==e['at'])
        try:
            rows = evaluate(bars,rates,i,i+16)
            factor = e['entry']*e['qty']/1000
            for row in rows.values():
                for key in ('ref','net','stress','cost','funding'):
                    row[key] *= factor
            if not isclose(rows['fixed']['net'],e['net'],abs_tol=1e-8):
                raise ValueError('reference mismatch')
            json.dumps(rows,allow_nan=False)
            e['paired'] = rows
        except Exception as exc:
            e.update(paired=None,paired_error=type(exc).__name__)
    return state,events


def main(coin):
    from transfer import _load
    old = json.loads(Path('ledger/state.json').read_text())
    engine.validate(old,coin)
    first = (old['next']-113*BAR)//DAY*DAY
    end = (int(time.time()*1000)-90000)//BAR*BAR
    if not DAY <= end-first <= 58*DAY:
        raise ValueError('invalid recovery window')
    bars,rates,_,hours = _load(old['market'],first,end)
    if bars[0]['time']!=first or bars[-1]['time']+BAR!=end:
        raise ValueError('incorrect bounds')
    state,events = advance(old,bars,rates,hours,coin,lambda:_load('BTC-USDT-SWAP',first,end)[0])
    state.update(observed_until=end,status='warmup' if end<=engine.START else 'observing')
    out = Path('result')
    out.mkdir(exist_ok=True)
    for name,value in [('state',state),('events',events)]:
        (out/(name+'.json')).write_text(json.dumps(value,sort_keys=True,allow_nan=False)+'\n')
    print(coin,state['status'],end,state['closed'],state['net'])


if __name__=='__main__':
    main(sys.argv[1])
