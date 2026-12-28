"""ECO136. Offline ALGO-240 reconciliation. Input must come from the same paper branch."""
import sys,json
from decimal import Decimal as D
from assessment import read,need

def verify(old,new,rows):
    p=old['position']
    due=p['at']+14400000
    for s in (old,new):
        need(s['mode']=='paper' and s['live'] is False and s['market']=='ALGO-USDT-SWAP'
             and s['minutes']==240 and s['version']=='V12.67' and s['observed_until']<1798758000000,'scope')
    need(new['observed_until']>=old['observed_until'] and old['observed_until']<=due,'order')
    exits=[r for r in rows if r['action']=='exit']
    if not exits:
        need(new['observed_until']<=due and new['closed']==old['closed'] and new['net']==old['net']
             and all(new['position'][k]==p[k] for k in ('qty','entry','at','entry_fee')),'missing receipt')
        return dict(state='pending',net=None)
    need(len(exits)==1 and new['closed']==old['closed']+1 and new['observed_until']>due,'coverage')
    r=exits[0]
    need(r['at']==p['at'] and r['exit_time']==due and r['price']>0 and
         (not new['position'] or new['position']['at']>p['at']),'time')
    def equal(a,b):need(abs(a-b)<D('1e-8'),'ledger mismatch')
    for k in ('qty','entry','entry_fee'):equal(r[k],p[k])
    cost=p['qty']*p['entry']
    proceeds=p['qty']*r['price']
    equal(cost*D('.0007'),p['entry_fee'])
    equal(proceeds*D('.0007'),r['exit_fee'])
    equal(proceeds-cost,r['gross'])
    net=proceeds-cost-r['exit_fee']-p['entry_fee']-r['funding']
    equal(net,r['net'])
    equal(net,new['net']-old['net'])
    return dict(state='paper_reconciled',net=net,execution_verified=False)
if __name__=='__main__':
    need(len(sys.argv)==3,'provide snapshot and journal delta')
    print(json.dumps(verify(read('raw140/algo.json'),read(sys.argv[1]),read(sys.argv[2])),default=str))
