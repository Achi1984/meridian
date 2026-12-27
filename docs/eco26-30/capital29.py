"""ECO29 · Frozen paper cost break-even and reference entry notional.

No rebalance or hypothetical joint account. Half-open journal intervals,
WLD held through end of exit candle. Opening notional plus entry fee is
a cash-coverage diagnostic only, never a derivative margin estimate.
All USDT thresholds refer to the recorded sample only.
"""
import json
from pathlib import Path
from decimal import Decimal as D
from datetime import datetime, timezone
from hashlib import sha256

BASE=Path(__file__).resolve().parents[1]
ALGO='v12-algo-240'

def read(path,digest,strip=False):
    data=path.read_bytes()
    if strip:
        data=data.rstrip()
    if sha256(data).hexdigest()!=digest:
        raise ValueError('snapshot mismatch')
    return data.decode()

def exposure(groups):
    # Rows are (entry, end, entry notional). Close before open at equal times.
    intervals=[]
    for name,rows in groups.items():
        last=None
        for start,end,amount in sorted(rows):
            if not start<end or amount<=0 or (last is not None and start<last):
                raise ValueError('invalid single-position interval')
            intervals.append((name,start,end,amount))
            last=end
    edges=sorted({x for _,s,e,_ in intervals for x in (s,e)})
    peak=0
    first=None
    joint=0
    for t,u in zip(edges,edges[1:]):
        active=[amt for _,s,e,amt in intervals if s<=t<e]
        if len(active)>1:
            joint+=u-t
        if sum(active)>peak:
            peak=sum(active)
            first=t
    return peak,first,joint

def account(initial,rows):
    balance=D(initial)
    free=[]
    trades=[]
    stress=D(0)
    turnover=D(0)
    for start,end,amount,closing,entry_fee,cost,paid,net in sorted(rows):
        if min(amount,closing)<=0 or not 0<=entry_fee<=cost:
            raise ValueError('invalid cashflow')
        free.append(balance-amount-entry_fee)
        balance+=net
        stress+=net-cost-max(0,paid)
        turnover+=amount+closing
        trades.append((start,end,amount))
    if not trades:
        raise ValueError('missing rows')
    return dict(initial=initial,n=len(trades),peak_entry=exposure({'one':trades})[0],
                min_cash_after_entry_and_fee=min(free),model_net=balance-initial,
                stress_net=stress,turnover=turnover,
                stress_extra_bp=max(0,stress)*10000/turnover,executable_net=None),trades

def run(base=BASE):
    src=base/'input'
    spec=read(base/'src/events.tsv','ff65c40a169ba028a589d703837f12e61cfdd9adcd80511be2f186ae9a060d74')
    report=json.loads(read(src/'report.json','702b5ae17fbd8fe62f516db168b975fbf9876ec5e2c71ac76d013edf1fe62516'),parse_float=D)
    ref=next(r for r in report['accounts'] if r['branch']==ALGO)
    algo=[]
    for line in spec.splitlines():
        branch,_,file,digest=line.split()
        if branch!=ALGO:
            continue
        for r in json.loads(read(src/branch/'events'/file,digest,True),parse_float=D):
            if r['action']=='exit':
                amount=r['entry']*r['qty']
                if abs(amount-1000)>D('1e-8'):
                    raise ValueError('different ALGO nominal')
                algo.append((r['at'],r['exit_time'],D(1000),r['qty']*r['price'],r['entry_fee'],
                             r['entry_fee']+r['exit_fee'],r['funding'],r['net']))
    doc=json.loads(read(src/'wld.json','ae9f62e5448d3a51b3284f0caafb8680131c052eaae8bcfd61b241240dab1a0e'),parse_float=D)
    rule=doc['rules']
    wld=[]
    stake=D(rule['stake_usdt'])
    baseline=doc['accounts']['baseline']
    for r in baseline['ledger']:
        wld.append((r['entry_ms'],r['exit_bar_ms']+rule['bar_minutes']*60000,stake,
                    stake*r['exit_fill']/r['entry_fill'],stake*rule['fee_per_side'],
                    r['fees']+r['slippage'],r['funding_paid'],r['net']))
    a,x=account(ref['initial_usdt'],algo)
    b,y=account(rule['initial_usdt'],wld)
    for z,expected,count in [(a,ref['realized_net_usdt'],ref['closed']),(b,baseline['net'],baseline['trades'])]:
        if abs(z['model_net']-expected)>D('1e-8') or z['n']!=count:
            raise ValueError('incomplete account')
    peak,first,joint=exposure({'ALGO240':x,'WLD':y})
    return dict(books={'ALGO240':a,'WLD':b},separate_initial=a['initial']+b['initial'],
                peak_entry_usdt=peak,first_peak_utc=datetime.fromtimestamp(first/1000,timezone.utc).isoformat(),
                overlap_minutes=D(joint)/60000,actual_margin=None,actual_fixed_costs=None,
                after_tax_net=None,state='BLOCKED')

if __name__=='__main__':
    print(json.dumps(run(),default=str,indent=2))
