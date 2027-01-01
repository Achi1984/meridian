"""Optional checks using separately reviewed agent files."""
import breadth_ref
from study710 import gt,pf,data

n=[0,0]
def breadth(a,b,peers,expected):
    assert breadth_ref.confirm(a,b,peers)==expected
    n[0]+=1

def allocation(events,cap,expected):
    assert list(cap_ref.allocate(events,cap))==expected
    n[1]+=len(events)

list(gt(breadth))
print('Signals',n[0])
import cap_ref
list(pf(data(),allocation))
print('Budget',n[1])
