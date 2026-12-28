"""ECO189. Independent closed V12 ledger attribution. No alternative exits."""
from pathlib import Path
from decimal import Decimal as D
from datetime import datetime
import json
from zoneinfo import ZoneInfo
base=Path(__file__).resolve().parents[1]
def read(p):
    return json.loads(p.read_bytes(),parse_float=D)
def check(ok):
    if not ok: raise ValueError('inconsistent V12 archive')
def same(x,y):
    check(abs(x-y)<D('1e-8'))
def journals():
    accounts=sorted(base.glob('raw160/accounts/v12-*.json'))
    check(len(accounts)==21)
    for file in accounts:
        name=file.stem
        state=read(file)
        check(state['live'] is False)
        files=[]
        for folder in ('raw80','raw130','raw135/new'):
            files.extend((base/folder/name).glob('*.json'))
        maker=name=='v12-maker108'
        if maker: files.extend(base.glob('raw85/events/*.json'))
        if name=='v12-algo-120': files.append(base/'raw155/52287564082-1.json')
        if name=='v12-algo-240': files.append(base/'raw160/delta.json')
        seen=set()
        net=0
        for path in sorted(files):
            for e in read(path):
                if e['action']!='exit': continue
                pos=e['position'] if maker else e
                coin=e.get('coin') or state['market'].split('-')[0]
                t=pos['at']
                u=e['at'] if maker else e['exit_time']
                check(1796083200000<=t<u<=state['observed_until']<1798758000000)
                check((coin,t) not in seen)
                seen.add((coin,t))
                px=pos['entry']
                close=pos['mark'] if maker else e['price']
                size=pos['qty'] if 'qty' in pos else pos['amount']/px
                check(min(px,close,size)>0)
                gross=(close-px)*size
                fee=size*(px*(2 if maker else 7)+close*7)/10000
                same(fee,e['cost'] if 'cost' in e else e['entry_fee']+e['exit_fee'])
                funding=pos['funding']
                result=gross-fee-funding
                same(result,e['net'])
                net+=result
                yield dict(account=name,coin=coin,maker=maker,signal=pos.get('signal',t),gross=gross,fees=fee,funding=funding,net=result)
        check(len(seen)==state['closed'])
        same(net,state['net'])
def stats(rows):
    return dict(count=len(rows),signals=len({(r['coin'],r['signal']) for r in rows}),
                negative=sum(r['net']<0 for r in rows),
                **{k:str(sum((r[k] for r in rows),D(0)).quantize(D('1e-8'))) for k in ('gross','fees','funding','net')})
def report():
    rows=list(journals())
    check(len(rows)==76)
    target=('ENA','ICP')
    maker=[r for r in rows if r['maker']]
    out={'all':stats(rows),'maker':stats(maker),
         'union':stats([r for r in rows if r['maker'] or r['coin'] in target]),
         'other':stats([r for r in rows if not r['maker'] and r['coin'] not in target]),
         'maker_by_coin':{c:stats([r for r in maker if r['coin']==c]) for c in sorted({r['coin'] for r in maker})}}
    for c in target:
        group=[r for r in rows if r['coin']==c]
        out[c]=stats(group)
        out['maker_'+c]=stats([r for r in group if r['maker']])
        out[c+'_outside_maker']=stats([r for r in group if not r['maker']])
        out[c+'_by_signal']={datetime.fromtimestamp(t/1000,ZoneInfo('Europe/Vienna')).isoformat():stats([r for r in group if r['signal']==t]) for t in sorted({r['signal'] for r in group})}
    return out
if __name__=='__main__':print(json.dumps(report(),indent=2))
