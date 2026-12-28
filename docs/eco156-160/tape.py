"""Market prints are not executable bids or our fills."""
import json,sys
from pathlib import Path
from datetime import datetime
from decimal import Decimal as D
root=Path(__file__).resolve().parents[1]
def inspect():
    a=json.loads((root/'raw160/exit_tape.json').read_bytes())['data'][::-1]
    t=1798463700000
    if not (len(a)==100 and int(a[0]['ts'])<t<int(a[-1]['ts'])<1798758000000):raise ValueError('window')
    for i,x in enumerate(a):
        if x['instId']!='ALGO-USDT-SWAP' or int(x['tradeId'])!=int(a[0]['tradeId'])+i or (i and int(x['ts'])<int(a[i-1]['ts'])):raise ValueError('sequence')
    side=[x for x in a if int(x['ts'])>=t and x['side']=='sell']
    prior,tag,body=(root/'raw160/prior.log').read_text().split(' ',2)
    if tag!='ALGO_240_PAPER' or json.loads(body)!=json.loads((root/'raw160/prior.json').read_text()):raise ValueError('baseline')
    stamp,tag,body2=(root/'raw160/close.log').read_text().split(' ',2)
    if tag!='ALGO_240_PAPER' or json.loads(body2)!=json.loads((root/'raw160/latest.json').read_text()):raise ValueError('exit log')
    dt=datetime.fromisoformat(stamp)
    ms=int(dt.timestamp())*1000+dt.microsecond//1000
    z=json.loads((root/'raw160/log_tape.json').read_bytes())['data'][::-1]
    if len(z)!=100 or not int(z[0]['ts'])<ms<int(z[-1]['ts'])<1798758000000:raise ValueError('window')
    for i,x in enumerate(z):
        if x['instId']!='ALGO-USDT-SWAP' or int(x['tradeId'])!=int(z[0]['tradeId'])+i or (i and int(x['ts'])<int(z[i-1]['ts'])):raise ValueError('sequence')
    sells=[x for x in z if int(x['ts'])>ms and x['side']=='sell']
    return dict(logged=stamp,delay_ms=ms-t,sell_after_log=sells[0]['px'],after_log_lots=sum(int(x['sz']) for x in sells if x['ts']==sells[0]['ts']),first_ms=int(side[0]['ts'])-t,px=side[0]['px'],same_ms_lots=sum(int(x['sz']) for x in side if x['ts']==side[0]['ts']),
                model_lots=D(str(json.loads(body)['position']['qty']))/10,last_open_logged=prior,fill=None)
if __name__=='__main__':print(json.dumps(inspect(),indent=2,default=str))
