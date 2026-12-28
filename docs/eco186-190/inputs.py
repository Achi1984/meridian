"""Only fixed booked starts. Verify 97 completed candles plus signed funding."""
from pathlib import Path
from statistics import median
from hashlib import sha256
from datetime import datetime
import csv,json,sys,math
root=Path(__file__).resolve().parents[1]
def read(n):return json.loads((root/n).read_bytes())
def need(x):
    if not x:raise ValueError('inconsistent evidence')
def ms(s):
    d=datetime.fromisoformat(s)
    need(s.startswith('2026-12-') and s.endswith('Z'))
    return int(d.timestamp())*1000+d.microsecond//1000
def verify(t,bars,rates,state):
    need(bars['code']==rates['code']=='0' and t%900000==0 and 1796083200000<t<1798758000000)
    seq=[]
    for r in reversed(bars['data']):
        need(len(r)==9 and r[-1]=='1')
        o,h,l,c,v=map(float,r[1:6])
        need(all(math.isfinite(x) and x>0 for x in (o,h,l,c,v)) and l<=min(o,c)<=max(o,c)<=h)
        seq.append(dict(time=int(r[0]),open=o,high=h,low=l,close=c,volume=v))
    need([b['time'] for b in seq]==list(range(t-97*900000,t,900000)))
    f={}
    for r in rates['data']:
        u=int(r['fundingTime'])
        need(r['instId']=='ALGO-USDT-SWAP' and u<t and u not in f and u%28800000==0)
        f[u]=float(r['realizedRate'])
    inside={b['time']:f[b['time']] for b in seq if b['time']%28800000==0}
    need(sha256(json.dumps([seq,inside],sort_keys=True,allow_nan=False).encode()).hexdigest()==state['tail'])
    b=seq[-1]
    need(b['close']==state['mark'] and b['high']>=1.02*seq[-4]['open'] and b['close']<b['open']
         and b['close']<=.995*b['high'] and b['volume']>=1.5*median(i['volume'] for i in seq[:-1]))
    return len(inside)
def rows():
    p=read('raw185/prev.json')
    cmd=read('raw190/commands.json')
    ledger=read('raw190/ledger.json')
    src=read('raw185/sources.json')
    refs=read('raw180/refs.json')
    out=[]
    with (root/'ALGO185.csv').open() as f:
        for x in csv.DictReader(f):
            if x['side']!='entry':continue
            t,h,j=int(x['model_ms']),x['h'],x['job']
            y,z=cmd.pop(j),ledger.pop(j)
            s=z['state']
            need(y['job']==p[j]['job'] and p[j]['ref']==z['ref'] and y['result']==p[j]['line'])
            need(src[y['ref']+'_'+h]['signal']==src[refs[j]+'_'+h]['signal'])
            clock,tag,body=y['result'].split(' ',2)
            need(json.loads(body)==s and tag=='ALGO_'+h+'_PAPER' and s['live'] is False)
            need(s['next']==s['observed_until']==t and s['cash']>0 and s['position'] is None and s['market']=='ALGO-USDT-SWAP')
            a,b,c=ms(y['command']),ms(clock),t+int(x['model_to_result'])
            need(t<a<=b<c and b==t+int(x['prior_log_lag']))
            k=verify(t,read(f'raw190/bars{t}.json'),read(f'raw190/rates{t}.json'),s)
            out.append(dict(h=h,t=t,prior_job=y['job'],tail=s['tail'],settlements=k,
                            prior_cmd_ms=a,inputs_by_ms=b,lag_ms=b-t,gap_to_booking_ms=c-b,
                            actual_created_ms=None,actual_received_ms=None))
    need(not cmd and not ledger and len(out)==11 and len(set(x['t'] for x in out))==6)
    return out
if __name__=='__main__':
    data=rows()
    writer=csv.DictWriter(sys.stdout,fieldnames=data[0],lineterminator='\n')
    writer.writeheader()
    writer.writerows(data)
