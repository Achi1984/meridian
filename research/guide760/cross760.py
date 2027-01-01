"""Optional explicit references from the agent branches."""
from study760 import *
import turn_ref
n=[0,0]

def turn(a,p,b,q,expected):
    assert turn_ref.classify(a,p,b,q)==expected
    n[0]+=1

def day(past,t,expected):
    assert day_ref.blocked(past,t)==expected
    n[1]+=1

list(gt(turn))
print('Signals',n[0])
import day_ref
list(pf(day))
for mode in MODES:
    simulate([r for r in okrows() if r['year']==2026],mode,day)
print('Limit checks',n[1])
