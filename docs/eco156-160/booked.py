"""ECO156 receipt check for a single ALGO-240 position, no shadow rules."""
from pathlib import Path
from decimal import Decimal as D
from datetime import datetime
import json
root=Path(__file__).resolve().parents[1]
def read(path):
    return json.loads((root/path).read_bytes(),parse_float=D)
def check(test):
    if not test:raise ValueError('ALGO receipt inconsistency')
def eq(a,b):check(abs(D(a)-D(b))<D('1e-8'))
def receipt():
    old=read('raw155/algo.json')
    row,=read('raw160/delta.json')
    acc=read('raw160/latest.json')
    proof=read('verify160/exit.json')
    stamp,kind,body=(root/'raw160/close.log').read_text().strip().split(' ',2)
    check(kind=='ALGO_240_PAPER' and json.loads(body,parse_float=D)==acc)
    logtime=datetime.fromisoformat(stamp)
    time=int(logtime.timestamp()*1000)
    check(stamp.endswith('Z') and acc['observed_until']+90000<=time<1798758000000)
    for k in ('initial','start','version','market','minutes','mode','live'):
        check(acc[k]==old[k])
    check(acc['mode']=='paper' and acc['live'] is False and acc['market']=='ALGO-USDT-SWAP' and acc['minutes']==240)
    check(old['closed']==4 and row['action']=='exit' and acc['closed']==5 and acc['position'] is None)
    check(row['at']==old['position']['at'] and row['exit_time']==proof['at']==row['at']+14400000)
    check(old['observed_until']<=row['exit_time'] and row['exit_time']+900000==acc['observed_until']==acc['next'])
    for k in ('entry','entry_fee','qty'):eq(old['position'][k],row[k])
    for k in ('entry','entry_fee','qty','funding','exit_fee','gross','net'):eq(row[k],proof[k])
    eq(row['price'],proof['exit'])
    eq(row['gross']-row['funding']-row['entry_fee']-row['exit_fee'],row['net'])
    eq(old['net']+row['net'],acc['net'])
    eq(old['cash']+row['gross']-row['exit_fee']-row['funding']+old['position']['funding'],acc['cash'])
    eq(acc['net'],proof['total'])
    eq(acc['equity'],acc['cash'])
    eq(acc['cash'],acc['initial']+acc['net'])
    return dict(receipt_verified=True,execution_verified=False,closed=acc['closed'],net=row['net'],total=acc['net'],
                cash=acc['cash'],log_utc=stamp,after_model_ms=time-row['exit_time'])
if __name__=='__main__':print(json.dumps(receipt(),indent=2,default=str))
