"""Existing Claude and Copilot long-only references, fictitious ALGO cases."""
import sys
from pathlib import Path
from decimal import Decimal as D
from replay import DAY,fixture,simulate,require
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'next'))
from references import load

def compare(a,b):
    claude=load(a,'65adcfd778f9ceb40725cd83267701fa803dbaec69f57fa608e33a3736b8b958','claude_cost')
    copilot=load(b,'3cee8400d86b4442801e9a9dcf61a2206cb0984970f231270fc2647b2b88fdd3','copilot_ledger')
    count=0
    for qty in range(1,7):
        for shift in (-2,0,2):
            c=fixture('TEST_ALGO',1,DAY+1000,DAY+14401000,qty,shift)
            c['funding']=0
            r=simulate(c)
            def fills(k):
                return [(D(p)/10000,D(n)*10) for p,n in r[k]['fills']]
            ref=claude.decompose(fills('entry'),fills('exit'))
            net=r['synthetic_net']/1000
            require(abs(float(ref.net)-float(net))<1e-10)
            row=dict(entry=c['entry']['arrival'],exit=c['exit']['arrival'],symbol='ALGO',
                     qty=qty*10,price_in=float(ref.entry_vwap),price_out=float(ref.exit_vwap),
                     funding=0,fees=float(ref.fees),net=float(net))
            require(copilot.verify([row],7)[0]==1)
            count+=1
    print(count,'synthetic ALGO cases matched')
if __name__=='__main__':compare(*map(Path,sys.argv[1:]))
