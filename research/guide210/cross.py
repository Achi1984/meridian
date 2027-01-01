"""Optional independent comparisons with the two reference functions."""
from math import isclose
import prepare, study, rho_ref, control_ref

original=prepare.rho
count=0

def check(*args):
    global count
    a,b=original(*args),rho_ref.rho(*args)
    assert a is b or isclose(a,b,abs_tol=1e-10)
    count+=1
    return a


if __name__=='__main__':
    prepare.rho=check
    prepare.trend()
    rows=study.load()
    sub=[r for r in rows if r['down']]
    ref=control_ref.expected([(r['start'],r['side'],r['base'],r['keep']) for r in sub])
    assert isclose(study.control(sub),ref,abs_tol=1e-10)
    print(count,len(sub),ref)
