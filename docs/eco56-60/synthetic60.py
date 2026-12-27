"""Only synthetic data for the archived Claude and Copilot reference modules."""
from replay60 import ROOT,size,D,FEE,check,execute
import sys
sys.path.insert(0,str(ROOT/'next'))
from references import load

def run():
    path=ROOT/'references55'
    claude=load(path/'cost_decomposition.py','65adcfd778f9ceb40725cd83267701fa803dbaec69f57fa608e33a3736b8b958','claude_cost')
    copilot=load(path/'ledger.py','3cee8400d86b4442801e9a9dcf61a2206cb0984970f231270fc2647b2b88fdd3','copilot_ledger')
    total=blocked=0
    for px in map(D,('.1','.125','.2')):
        lots,_=size({px:10,px+D('.001'):700},D(500))
        for jump in map(D,('-.002','0','.002')):
            for rate in map(D,('-.001','0','.001')):
                v,ent=execute({px+jump:10,px+jump+D('.001'):700},lots,True)
                w,ex=execute({px:700},lots,False)
                fees=(v+w)*FEE
                net=w-v-fees-rate*v
                norm=lambda fills:[(p,D(q*10)) for p,q in fills]
                cost=claude.decompose(norm(ent),norm(ex),[(rate,v)])
                check(abs(cost.net-net)<D('1e-12'))
                row=dict(entry=100,exit=200,symbol='ALGO',qty=lots*10,price_in=float(cost.entry_vwap),
                         price_out=float(cost.exit_vwap),funding=float(rate*v),fees=float(fees),net=float(net))
                try:ok=copilot.verify([row],7)[0]==1
                except ValueError as exc:
                    if str(exc)!='sleeve budget':raise
                    ok=False
                check(ok==(v*(1+FEE)<=500))
                total+=1
                blocked+=not ok
    return total,blocked
if __name__=='__main__':print(run())
