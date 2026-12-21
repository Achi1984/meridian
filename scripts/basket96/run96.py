"""Private state per simulation, confirmed OKX public candles only."""
from importlib.util import module_from_spec,spec_from_file_location
import json
from pathlib import Path
import sys
import time

from engine96 import MARKETS, MODES, seed, advance, validate
from paper import BAR, DAY

START=1797857100000


def algo_engine():
    spec=spec_from_file_location('algo96',Path(__file__).resolve().parents[1]/'reversal480/runner480.py')
    module=module_from_spec(spec)
    spec.loader.exec_module(module)
    module.START=START
    module.VERSIONS={'ALGO':'V12.91'}
    return module


def check(s):
    validate(s)
    if (s['version'],s['role'],s['start'],s['mode'],s['minutes'])!=('V12.92','paper',START,'fixed',480):
        raise ValueError('portfolio identity')


def portfolio(s,end,load):
    check(s)
    first=(s['next']-97*BAR)//DAY*DAY
    if not DAY<=end-first<=58*DAY:
        raise ValueError('invalid recovery window')
    bars,rates={},{}
    for c in MARKETS:
        b,r,_,hours=load(c+'-USDT-SWAP',first,end)
        if b[0]['time']!=first or b[-1]['time']+BAR!=end or hours not in (1,2,4,8) or set(r)!=set(range(first,end,hours*4*BAR)):
            raise ValueError('incomplete market '+c)
        bars[c],rates[c]=b,r
    baseline=s.copy()
    prior=baseline.pop('comparisons',{})
    new,events=advance(baseline,bars,rates)
    new['comparisons']={}
    for mode in MODES[1:]:
        try:
            alt=prior.get(mode,seed(START,mode))
            if alt['mode']!=mode or alt['start']!=START or alt['minutes']!=480 or alt['next']!=s['next']:
                raise ValueError('inconsistent comparison')
            result,details=advance(alt,bars,rates)
            new['comparisons'][mode]=result
            if details:
                events.append(dict(action='comparison',mode=mode,events=details))
        except (ValueError,TypeError,KeyError,ArithmeticError) as error:
            new['comparisons'][mode]=dict(error=type(error).__name__)
    check(new)
    new.update(observed_until=end,status='warmup' if end<=START else 'observing')
    return new,events


if __name__=='__main__':
    if sys.argv[1:] == ['ALGO']:
        algo_engine().main()
    elif sys.argv[1:] == ['portfolio']:
        from transfer import _load
        old=json.loads(Path('ledger/state.json').read_text())
        end=(int(time.time()*1000)-90000)//BAR*BAR
        state,events=portfolio(old,end,_load)
        Path('result').mkdir(exist_ok=True)
        for key,data in [('state',state),('events',events)]:
            Path('result',key+'.json').write_text(json.dumps(data,sort_keys=True,allow_nan=False)+'\n')
        print('Portfolio',state['status'],end,state['equity'],state['closed'])
    else:
        raise ValueError('unknown simulation')
