"""Archived modules, synthetic long-only comparisons at exact fee multiples."""
from guard65 import simulate,require
from pathlib import Path
from decimal import Decimal as D
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'next'))
from references import load

def run():
    path=ROOT/'references55'
    c=load(path/'cost_decomposition.py','65adcfd778f9ceb40725cd83267701fa803dbaec69f57fa608e33a3736b8b958','claude_cost')
    p=load(path/'ledger.py','3cee8400d86b4442801e9a9dcf61a2206cb0984970f231270fc2647b2b88fdd3','copilot_ledger')
    count=0
    for limit in (10000,15000,20000):
        for qty in (1,100,1000):
            for depth in (1,25,1000):
                r=simulate(500000000,qty,limit,14,7,[(limit-100,depth),(limit,depth),(limit+100,500)])
                fills=[(D(t)/100000,D(q*10)) for t,q,bp in r.fills.values()]
                amount=r.filled*10
                exit_px=D(limit)/100000
                ref=c.decompose(fills,[(exit_px,D(amount))])
                fees=D(r.fees)/1000000+exit_px*amount*7/10000
                net=exit_px*amount-D(r.value)/1000000-fees
                require(abs(ref.net-net)<D('1e-12'),'cost disagreement')
                row=dict(entry=100,exit=200,symbol='ALGO',qty=amount,price_in=float(ref.entry_vwap),
                         price_out=float(exit_px),funding=0,fees=float(fees),net=float(net))
                require(p.verify([row],7)[0]==1,'ledger disagreement')
                count+=1
    return count
if __name__=='__main__':print(run())
