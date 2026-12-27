"""Optional synthetic comparison only. Requires two specific, pre-existing local modules."""
import importlib.util
import hashlib
from decimal import Decimal as D
from pathlib import Path
import sys
from depth import DAY, example, paired, check, F

def load(path,digest,name):
    check(hashlib.sha256(path.read_bytes()).hexdigest()==digest,'unexpected reference')
    spec=importlib.util.spec_from_file_location(name,path)
    mod=importlib.util.module_from_spec(spec)
    sys.modules[name]=mod
    spec.loader.exec_module(mod)
    return mod

def verify(claude,copilot):
    c=load(claude,'65adcfd778f9ceb40725cd83267701fa803dbaec69f57fa608e33a3736b8b958','claude_cost')
    p=load(copilot,'3cee8400d86b4442801e9a9dcf61a2206cb0984970f231270fc2647b2b88fdd3','copilot_ledger')
    total=0
    for qty in range(1,6):
        for move in (-3,0,7):
            a=example(quantity=qty)
            b=example(DAY+1000,'sell',qty,11,move)
            net=paired(a,b,F(-1,10),0)['net']
            def convert(z):return [(D(price)/100,D(n)*10) for price,n in z['fills']]
            ref=c.decompose(convert(a),convert(b),[(D('0.001'),D(10))],
                tuple(D(x)/100 for x in a['bbo']),tuple(D(x)/100 for x in b['bbo']))
            check(abs(F(ref.net)-net/10)<F(1,10**18),'Claude net')
            check(abs(F(ref.entry_slippage+ref.exit_slippage)-
                      (a['spread']+b['spread']+a['impact']+b['impact'])/10)<F(1,10**18),'Claude shortfall')
            row=dict(entry=DAY,exit=DAY+1000,symbol='ALGO',qty=qty*10,
                     price_in=float(a['full_vwap']/100),price_out=float(b['full_vwap']/100),
                     fees=float((a['fee']+b['fee'])/10),funding=.01,net=float(net/10))
            n,value=p.verify([row],7)
            check(n==1 and abs(value-float(net/10))<1e-10,'Copilot net')
            total+=1
    print(total,'synthetic long round trips matched both references / LOCKED')

if __name__=='__main__':verify(*map(Path,sys.argv[1:]))
