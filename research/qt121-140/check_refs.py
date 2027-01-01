from windows140 import cases, hold, STATIC
from passive_ref import hold as reference
import numpy as np
n=0
for key,p,t,f in cases():
    for w in STATIC.values():
        np.testing.assert_allclose(hold(p.RE81,w,f)[0],reference(p.RE81.tolist(),w,f),rtol=0,atol=1e-8)
        n+=1
print(n,'passive windows checked')
import json
from funding_ref import stress as check
from execution140 import stress
values=[1000*w for w in json.load(open('mt140.json'))['weights'].values()]
for args in [(0,0,values,1),(0,0,values,2),(4,1,[5,-10],22),(0,0,[None],1)]:
    left,right=stress(*args),check(*args)
    if left is None or right is None:
        if left is not right:
            raise ValueError('missing funding')
    else:
        np.testing.assert_allclose(left,right,atol=1e-10)
print('4 stress cases matched')
