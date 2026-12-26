"""PYTHONPATH=../m1823_reference python crosscheck.py"""
from prepare import *
import reference
guard()
e=build()
u=e.drop_duplicates('day')
assert all(reference.signal(i.eth,i.btc,i.eth-i.de,i.btc-i.db)==bool(i.yes) for i in u.itertuples())
t=read('tests.csv')
np.testing.assert_allclose(reference.holm(t.p.tolist()),t.holm,atol=1e-12)
v=read('all.csv').query('hedge>0').merge(e[['id','solo1','solo2','S','S2']],on='id',validate='m:1')
r=[reference.hedged(i.S if i.c==1 else i.S2,i.solo1 if i.hedge==1 else i.solo2,i.anchor,i.fin,i.fee) for i in v.itertuples()]
np.testing.assert_allclose(r,v.ret,atol=1e-12)
print('matched',len(u),len(v),len(t))
