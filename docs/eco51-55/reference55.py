"""Existing pinned modules only. Fictitious clock, price and amounts."""
from sizing53 import ROOT,D,sys,audit
from pathlib import Path
sys.path.insert(0,str(ROOT/'next'))
from references import load

def run(a,b):
    claude=load(a,'65adcfd778f9ceb40725cd83267701fa803dbaec69f57fa608e33a3736b8b958','claude_cost')
    copilot=load(b,'3cee8400d86b4442801e9a9dcf61a2206cb0984970f231270fc2647b2b88fdd3','copilot_ledger')
    count=0
    for px in map(D,('0.1','0.125','0.2')):
        for lots in (100,200,249,250,251,399,400,499,500):
            qty=10*lots
            for rate in map(D,('-.001','0','.001')):
                close=px+D('.001')
                cost=claude.decompose([(px,qty)],[(close,qty)],[(rate,qty*px)])
                paid=rate*qty*px
                fee=qty*(px+close)*7/10000
                net=qty*(close-px)-fee-paid
                assert cost.net==net and cost.fees==fee
                test=audit(500,10,D(500)/(lots*10+D(1)),lots,qty*px,qty*px*7/10000)
                row=dict(entry=100,exit=200,symbol='ALGO',qty=qty,price_in=float(px),
                         price_out=float(close),funding=float(paid),fees=float(fee),net=float(net))
                try:ok=copilot.verify([row],7)[0]==1
                except ValueError as exc:
                    if str(exc)!='sleeve budget':raise
                    ok=False
                assert ok!=test['with_fee_above']
                count+=1
    return count
if __name__=='__main__':print(run(*map(Path,sys.argv[1:])))
