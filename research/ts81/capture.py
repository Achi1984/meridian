"""Public REST probes only. Optional signal file supplied by an independent observer."""
import json,subprocess,time,sys
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal as D
from pathlib import Path

ROOT=Path(__file__).resolve().parent
def now():
    return time.time_ns()//1000000

def get(route):
    raw=subprocess.check_output(['curl','-fsS','--max-time','12','https://www.okx.com/api/v5/'+route])
    obj=json.loads(raw)
    if obj['code']!='0' or len(obj['data'])!=1:
        raise ValueError('incomplete response')
    return obj['data'][0]

def probe(asset,signal=None):
    inst=asset+'-USDT-SWAP'
    if asset not in ('ALGO','WLD'):
        raise ValueError('instrument')
    out=dict(instrument=inst,signal=signal,started=now())
    try:
        spec=get('public/instruments?instType=SWAP&instId='+inst)
        out['spec']={k:spec[k] for k in ('instId','state','ctType','ctValCcy','ctVal','ctMult','minSz','lotSz','tickSz')}
        out['request']=now()
        out['book']=get('market/books?instId='+inst+'&sz=1')
        out['received']=now()
    except (ValueError,KeyError,subprocess.SubprocessError,OSError) as err:
        out['gap']=type(err).__name__
    return out

def assess(x,side,stake):
    if side not in ('buy','sell') or stake<=0:
        raise ValueError('order')
    if 'gap' in x:
        return {'state':'gap'}
    s,b=x['spec'],x['book']
    t=int(b['ts'])
    inst=x['instrument']
    if (s['instId']!=inst or s['state']!='live' or s['ctType']!='linear'
        or s['ctValCcy']+'-USDT-SWAP'!=inst or D(s['ctMult'])!=1):
        raise ValueError('instrument spec')
    bid,bs=map(D,b['bids'][0][:2])
    ask,az=map(D,b['asks'][0][:2])
    lot,minimum,unit,tick=map(D,[s['lotSz'],s['minSz'],s['ctVal'],s['tickSz']])
    if not all(z.is_finite() and z>0 for z in (bid,ask,bs,az,unit,lot,minimum,tick)) or bid>=ask or bid%tick or ask%tick:
        raise ValueError('malformed book')
    px,size=(ask,az) if side=='buy' else (bid,bs)
    contracts=(D(str(stake))/(px*unit*lot)).to_integral_value(rounding='ROUND_FLOOR')*lot
    observation=x['signal']
    origin=x['request'] if observation is None else observation['observed_ms']
    if observation is not None and (observation['instrument']!=inst or observation['side']!=side
        or observation['model_ms']>origin or origin>x['started'] or not observation['id']):
        raise ValueError('signal mismatch')
    delay=x['received']-origin
    fresh=(origin<=x['request']<=t<=x['received'] and x['received']-t<=1000 and delay<=5000)
    return dict(state='snapshot' if fresh else 'unverified_time',probe_only=observation is None,
                exchange_ms=t,receipt_ms=x['received'],delay_ms=delay,
                model_to_observed_ms=None if observation is None else origin-observation['model_ms'],
                spread_bp=float(20000*(ask-bid)/(ask+bid)),side=side,price=str(px),
                contracts=str(contracts),available=str(size),notional=str(px*contracts*unit),
                fits_top=(minimum<=contracts<=size) if fresh else None,fill=None)

if __name__=='__main__':
    if len(sys.argv)==2:
        sig=json.loads(Path(sys.argv[1]).read_text())
        x=probe(sig['instrument'].split('-')[0],sig)
        print(json.dumps(dict(raw=x,assessment=assess(x,sig['side'],sig['stake']))))
    else:
        with ThreadPoolExecutor(2) as pool:
            print(json.dumps(list(pool.map(probe,['ALGO','WLD'])),indent=2))
