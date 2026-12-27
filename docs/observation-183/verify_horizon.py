"""Optional independent numerical check, using already installed SciPy."""
import numpy as np
from scipy.stats import binom
from horizon import minimum

if __name__=="__main__":
    n=np.arange(50,6001)
    for k in (178,1000,5000):
        c=binom.isf(.05/k,n,.5)+1
        for p in (13,12,11):
            prob=binom.sf(c-1,n,p/20)
            i=np.flatnonzero(prob>=.8)[0]
            a,b,s,t=minimum(k,p)
            if not ((a,b)==(n[i],c[i]) and abs(t-prob[i])<1e-12
                    and abs(s-binom.sf(b-1,a,.5))<1e-12):
                raise ValueError("disagreement")
    print("9 design calculations matched / LOCKED")
