"""Reconcile live shadow decisions and a separate lot-rounding stress on frozen data."""
import csv,math,json,sys
from pathlib import Path
from execution import plan,NAMES,M,FEE,guard,clock
from history import RULES
def validate(folder,ratesfile,paths):
    guard(clock())
    rates={int(k):v for k,v in json.loads(ratesfile.read_text())['rates'].items()}
    guard(max(rates))
    rows=list(csv.DictReader((folder/'signals.csv').read_text().splitlines()))
    expected={r['rule']:r for r in csv.DictReader((folder/'accounts.csv').read_text().splitlines()) if r['bps']=='7' and r['lag']=='0'}
    out={}
    for n in NAMES:
        cash=lots=1000.
        free=count=0
        for r in rows:
            t=int(r['signal'])
            guard(t+720*M)
            b=json.loads((paths/f'{t}.json').read_text())
            series={}
            for k in range(0,481,15):
                a=t+k*M
                series[a]=dict(oi=1+float(r['oi4']) if k==240 else 1,rate=rates.get(a),
                    bars=dict(close=b[k-1]['close'] if k else None,previous=b[k-31]['close'] if k>=31 else None,
                              opens=[v['open'] if v['volume'] else None for v in b[k:k+7]]))
            x,y,c,end=plan(n,t,series,t+480*M)
            if (end-t)//M!=(240 if n=='Control' else int(r[RULES[n]])):raise ValueError((n,t,'decision'))
            if t+5*M<free:continue
            free=end
            unit=y-x-FEE*(x+y)+c
            cash+=min(1000,cash)/x*unit
            lots+=10*math.floor(min(1000,lots)/(1+FEE)/x/10)*unit
            count+=1
        ref=expected[RULES[n]]
        if count!=int(ref['n']) or abs(cash-1000-float(ref['net']))>1e-6:raise ValueError(n)
        out[n]=dict(decisions=len(rows),completed=count,net=round(cash-1000,6),
                    lot_only_net=round(lots-1000,6),delta=round(lots-cash,6))
    return out
if __name__=='__main__':print(json.dumps(validate(*map(Path,sys.argv[1:])),indent=2))
