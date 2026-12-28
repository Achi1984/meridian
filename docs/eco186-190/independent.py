"""ECO187. Read-only verification of the six pre-existing signal windows."""
from decimal import Decimal as D
from datetime import datetime
import csv, json, hashlib
from pathlib import Path
base=Path(__file__).resolve().parents[1]
def read(x):
    return json.loads((base/x).read_bytes())
def require(ok, detail):
    if not ok:
        raise ValueError(detail)
def window(t):
    xs=read(f'raw190/bars{t}.json')
    ys=read(f'raw190/rates{t}.json')
    require(xs['code']==ys['code']=='0' and 1796083200000<t<1798758000000,'period')
    raw=xs['data'][::-1]
    require(len(raw)==97,'count')
    tape=[]
    for i,c in enumerate(raw):
        require(int(c[0])==t-(97-i)*900000 and c[-1]=='1','missing bar')
        o,h,l,z,v=map(float,c[1:6])
        require(0<l<=min(o,z)<=max(o,z)<=h and v>0,'OHLCV')
        tape.append(dict(time=int(c[0]),open=o,high=h,low=l,close=z,volume=v))
    rates={}
    for y in ys['data']:
        k=int(y['fundingTime'])
        require(k<t and y['instId']=='ALGO-USDT-SWAP' and k%28800000==0 and k not in rates,'funding')
        if k>=t-97*900000:
            rates[k]=float(y['realizedRate'])
    require(sorted(rates)==[int(r[0]) for r in raw if not int(r[0])%28800000],'settlement count')
    payload=json.dumps([tape,rates],sort_keys=True,allow_nan=False)
    pin=hashlib.sha256(payload.encode()).hexdigest()
    o,h,l,z,v=map(D,raw[-1][1:6])
    vols=sorted(D(x[5]) for x in raw[:-1])
    require(h*100>=102*D(raw[-4][1]) and z<o and z*1000<=995*h and 4*v>=3*(vols[47]+vols[48]),'rule')
    return pin,float(z),len(rates)
prev=read('raw185/prev.json')
out=[]
with (base/'ALGO185.csv').open() as f:
    for row in csv.DictReader(f):
        if row['side']!='entry':continue
        p=prev[row['job']]
        when,tag,body=p['line'].split(' ',2)
        state=json.loads(body)
        t=int(row['model_ms'])
        pin,z,n=window(t)
        require(tag==f"ALGO_{row['h']}_PAPER" and state['position'] is None and state['cash']>0 and state['live'] is False,'paper')
        require(state['market']=='ALGO-USDT-SWAP' and z==state['mark'] and p['until']==state['observed_until']==state['next']==t,'state')
        require(p['tail']==state['tail']==pin,('hash',t,pin,p['tail']))
        d=datetime.fromisoformat(when)
        lag=int(d.timestamp())*1000+d.microsecond//1000-t
        require(int(row['previous_run'])==p['run_id'] and 90000<=lag==int(row['prior_log_lag'])<int(row['model_to_result']),'time')
        out.append(dict(h=int(row['h']),t=t,funding_count=n,hash=pin,prior_log_lag_ms=lag,receipt=None))
require(len({(r['h'],r['t']) for r in out})==len(out)==11 and len({r['t'] for r in out})==6,'coverage')
print(json.dumps(out,indent=2))
