from pathlib import Path
import sys,json
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'ok90'))
from risk90 import inputs,signals_ok,run50,portfolio,START
from replay85 import weekly,test_matrix,holm,size,half
KEY=['venue','coin','day']

def load():
    raw=inputs()
    ok,_=signals_ok()
    sig={('OKX',s.coin,str(s.day)):(s.stop,s.funding) for s in ok}
    for s in run50.setup(run50.inputs(),'funding','normal'):
        sig['Binance',s.coin,str(s.day)]=s.stop,s.funding
    ledger=pd.concat(pd.read_csv(ROOT/f'ok85/ledger{i}.csv') for i in range(7))
    base=ledger.query("share==0.5 and status=='proxy'").copy()
    schedules=pd.concat(pd.read_csv(ROOT/f'ok70/{v}_both_{b}.csv').assign(venue=v,bp=b)
                        for b in [10,20] for v in ['OKX','Binance'])
    base=base.merge(schedules[KEY+['bp','minutes','partial']],how='left',on=KEY+['bp'],validate='one_to_one')
    if len(base)!=316 or not base.day.between('2021-12-01','2026-11-25').all(): raise ValueError('scope')
    vols={}
    for i in range(7):
        for v,c,d,z in map(json.loads,(ROOT/f'ok70/volume{i}.jsonl').read_text().splitlines()):
            if (v,c,d) in vols: raise ValueError('duplicate')
            vols[v,c,d]=z
    return base,vols,raw,sig

def features(vols):
    """Cross-check OKX closes against the prior hash-validated multi-month export."""
    from source65 import paths
    import math
    pre=pd.read_csv('pre95.csv',float_precision='round_trip').rename(columns={'funding':'forecast'})
    found={}
    for r in paths():
        key=('OKX',r['inst'].replace('-USDT-SWAP','USDT'),r['day'])
        bars=[r['bars'][str(i)] for i in range(-60,0)]
        if key not in vols or [b[4] for b in bars]!=vols[key]: raise ValueError(key)
        closes=[b[2] for b in bars]
        found[key]=math.sqrt(math.fsum(math.log(y/x)**2 for x,y in zip(closes,closes[1:])))
    for i,r in pre.iterrows():
        if r.venue!='OKX': continue
        rv=found[r.venue,r.coin,r.day]
        if pd.notna(r.rv) and not math.isclose(r.rv,rv,rel_tol=1e-10): raise ValueError(r.coin)
        pre.at[i,'rv']=rv
    return pre
