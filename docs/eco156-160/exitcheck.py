"""Model arithmetic only. Latest exchange funding series implies an eight-hour cadence."""
import json
from decimal import Decimal as D
from pathlib import Path
root=Path(__file__).resolve().parents[1]
def check(ok):
    if not ok: raise ValueError('input or coverage')
def read(path):
    return json.loads((root/path).read_bytes(),parse_float=D)
def rows(name):
    x=read('raw160/'+name+'.json')
    check(x['code']=='0')
    return x['data'][::-1]
def compute():
    s=read('raw155/algo.json')
    p=s['position']
    check(s['live'] is False and s['closed']==4 and s['minutes']==240 and s['market']=='ALGO-USDT-SWAP')
    t0=p['at']
    t1=t0+14400000
    check(t0<s['observed_until']<t1<1798758000000)
    bars=rows('bars')
    check(len(bars)==17)
    for i,r in enumerate(bars):
        check(int(r[0])==t0+900000*i and r[-1]=='1')
        op,hi,lo,cl=map(D,r[1:5])
        check(0<lo<=min(op,cl)<=max(op,cl)<=hi)
    entry,price=D(bars[0][1]),D(bars[16][1])
    check(entry==p['entry'])
    qty=p['qty']
    check(abs(entry*qty-s['initial'])<D('1e-8'))
    rates=rows('funding')
    tape=rows('exit_tape')
    check(all(r['instId']==s['market'] for r in rates+tape))
    clocks=[int(x['fundingTime']) for x in rates]
    check(len(clocks)==5 and all(b-a==28800000 for a,b in zip(clocks,clocks[1:])))
    check(clocks[-1]<t0<t1<clocks[-1]+28800000 and p['funding']==0)
    funding=D(0)
    gross=qty*(price-entry)
    entry_fee=qty*entry*D('0.0007')
    exit_fee=qty*price*D('0.0007')
    check(abs(entry_fee-p['entry_fee'])<D('1e-8'))
    net=gross-entry_fee-exit_fee-funding
    check(int(tape[0]['ts'])<t1<int(tape[-1]['ts'])<1798758000000)
    for a,b in zip(tape,tape[1:]):
        check(int(a['tradeId'])+1==int(b['tradeId']) and int(a['ts'])<=int(b['ts']))
    sells=[x for x in tape if int(x['ts'])>=t1 and x['side']=='sell']
    first=[x for x in sells if x['ts']==sells[0]['ts']]
    return dict(entry=entry,exit=price,at=t1,qty=qty,gross=gross,entry_fee=entry_fee,exit_fee=exit_fee,
                funding=funding,funding_assumption='observed 8h spacing continues',net=net,total=s['net']+net,
                first_sell_delay_ms=int(first[0]['ts'])-t1,first_sell_px=first[0]['px'],
                same_ms_lots=sum(D(x['sz']) for x in first),trade_ids=[x['tradeId'] for x in first],
                execution_verified=False,receipt_verified=False)
if __name__=='__main__':print(json.dumps(compute(),default=str,indent=2))
