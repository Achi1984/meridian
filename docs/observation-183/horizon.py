"""Design sensitivity only. No inputs, outcomes, or change to the frozen plan."""
from math import comb

def minimum(k,p,limit=6000):
    """Exact upper binomial tails. Alternative p/20, null 1/2."""
    if type(k)!=int or k<1 or type(p)!=int or not 10<p<20:
        raise ValueError('design')
    # At zero trials the first rejecting count is 1. Adding one trial
    # either preserves the boundary or moves it up one success.
    c=1
    null=alt=0
    d=1
    for n in range(1,limit+1):
        m=comb(n-1,c-1)
        null=2*null+m
        add=m*p**c*(20-p)**(n-c)
        alt=20*alt+add
        d*=20
        if 20*k*null>2**n:
            null-=m*n//c
            alt-=add*n//c
            c+=1
        if n>=50 and 5*alt>=4*d:
            return n,c,null/2**n,alt/d
    return None

if __name__=='__main__':
    for k in (178,1000,5000):
        for p in (13,12,11):
            n,c,alpha,power=minimum(k,p)
            print(k,p*5,n,c,round(alpha,9),round(power,6),
                  *(round(n/r,2) for r in (60,75,100)))
