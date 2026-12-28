from pathlib import Path
from decimal import Decimal as D
import json,hashlib
from reservations import need
base=Path(__file__).resolve().parents[1]
def read(p):return json.loads((base/p).read_bytes(),parse_float=D)
def calculate():
    x=read('verify140/result.json')
    ref=read('independent135/results.json')['v12']
    peak=D(x['gross_peak']['amount'])
    need(abs(peak-D(ref['peak']['notional']))<D('.00001') and x['gross_peak']['vienna']==ref['peak']['t'],'peak')
    need(x['closed']==ref['closed']==74 and x['distinct_closed']==37,'coverage')
    need(D(x['open_algo_sum'])==5000 and len(x['open_algo'])==5,'open')
    need(hashlib.sha256((base/'raw105/freeze-183/freeze.json').read_bytes()).hexdigest()=='839b9264ba5d11698433c5faf2b667fe0f015256952c5dddc0fb204315aa4dde','freeze')
    s=read('raw140/algo.json')
    need(not s['live'] and s['position']['at']==1798449300000 and s['closed']==4 and s['observed_until']<1798758000000,'reconcile newer exit')
    schedule=[]
    for c in (1000,10000,50000):
        schedule.append(dict(capital=c,one_x_gap=max(peak-c,0),gross_pct=100*peak/c,loss_1_pct=peak/c,loss_5_pct=5*peak/c,
                             algo_cluster_pct=100*D(x['open_algo_sum'])/c))
    return dict(asof=s['observed_until'],due=s['position']['at']+14400000,exit=None,realized=s['net'],marked=s['equity']-s['initial'],
                coincident_loss=x['worst_multi'],capital=schedule,release=False)
if __name__=='__main__':print(json.dumps(calculate(),default=str,indent=2))
