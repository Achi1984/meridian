"""ECO148. Standalone reconstruction of realized model P&L from archived exit records."""
from pathlib import Path
from decimal import Decimal as D
import json

ROOT = Path(__file__).resolve().parents[1]
def read(p):
    return json.loads(p.read_bytes(),parse_float=D)
def check(test,context):
    if not test:
        raise ValueError(context)
def equal(x,y,context):
    check(abs(x-y)<D('1e-8'),context)
def empty():
    return dict(exits=0,gross=D(0),fees=D(0),funding=D(0),net=D(0),loss_only=D(0),flipped=0,losses=0)

def run():
    totals=empty()
    coins,accounts,clusters={},{},{}
    for state in sorted(ROOT.glob('raw135/acct/v12-*.json')):
        name=state.stem
        s=read(state)
        check(s['live'] is False and 1767225600000<=s['start']<s['observed_until']<1798758000000,name)
        acc=accounts[name]=empty()
        seen=set()
        inputs=[ROOT/base/name for base in ('raw80','raw130','raw135/new')]
        if name=='v12-maker108':
            inputs.append(ROOT/'raw85/events')
        for folder in inputs:
            for file in sorted(folder.glob('*.json')):
                for trade in read(file):
                    if trade['action']!='exit':
                        continue
                    position=trade.get('position',trade)
                    ticker=trade.get('coin') or s['market'].split('-')[0]
                    opened=position['at']
                    closed=trade.get('exit_time',trade['at'])
                    check(ticker and s['start']<=opened<closed<=s['observed_until'],file)
                    group=f'{ticker}@{opened}'
                    check(group not in seen,file)
                    seen.add(group)
                    a=position['entry']
                    b=trade['price'] if 'price' in trade else position['mark']
                    principal=position['amount'] if 'amount' in position else a*position['qty']
                    check(min(a,b,principal)>0,file)
                    if 'qty' in position:
                        equal(principal,a*position['qty'],file)
                    gross=principal*(b-a)/a
                    if 'gross' in trade:
                        equal(gross,trade['gross'],file)
                    fees=trade['cost'] if 'cost' in trade else position['entry_fee']+trade['exit_fee']
                    check(fees>=0,file)
                    funding=position['funding']
                    net=gross-fees-funding
                    equal(net,trade['net'],file)
                    for bucket in [totals,acc,coins.setdefault(ticker,empty()),clusters.setdefault(group,empty())]:
                        bucket['exits']+=1
                        bucket['gross']+=gross
                        bucket['fees']+=fees
                        bucket['funding']+=funding
                        bucket['net']+=net
                        bucket['loss_only']+=min(D(0),net)
                        bucket['flipped']+=int(gross>0 and net<0)
                        bucket['losses']+=int(net<0)
        check(acc['exits']==s['closed'],name)
        equal(acc['net'],s.get('realized',s['net']),name)
    check(len(accounts)==21 and totals['exits']==74 and len(clusters)==37,'scope')
    return dict(totals=totals,coins=coins,accounts=accounts,clusters=clusters)
if __name__=='__main__':
    print(json.dumps(run(),default=str,indent=2,sort_keys=True))
