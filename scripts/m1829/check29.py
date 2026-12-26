from decimal import Decimal
from make29 import *
import reference as ref
a=panel()
def opt(x):return None if pd.isna(x) else Decimal(str(x))
n=0
for v in a.itertuples():
 vals=[opt(i) for i in [v.coinret,v.prev,v.btc,v.eth,v.market,v.peer,v.breadth,v.prior]]
 score,label=ref.classify(*vals)
 if v.recovery and v.label!='missing':
  assert abs(float(score)-v.score)<1e-10,(v.id,v.h,v.score,score)
  n+=1
 if all(x is not None for x in vals):assert label==v.label,(v.id,v.h,label,v.label)
x=a.query('h==24').copy()
check()
with open('order') as f:z=pd.read_csv(f,sep=' ',header=None,names=['id','flag','sort'],float_precision='round_trip')
x=x.merge(z,on='id',validate='1:1')
assert (x.recovery==x.flag).all()
for d,g in x.groupby('day'):
 flag=bool(g.recovery.iloc[0]);y=g.sort_values(['sort','coin'] if flag else ['coin'])
 assert ref.order(list(zip(g.coin,g.score)),flag)==y.coin.tolist()
t=read('tests.csv')
p=t.p.tolist()
np.testing.assert_allclose(np.array(ref.holm(p),dtype=float),t.holm106,atol=1e-10)
for f in ['m1827/legacy','m1827/tests','m1828/tests','m1828/dominance']:p+=read('../'+f+'.csv').p.tolist()
np.testing.assert_allclose(np.array(ref.holm(p)[:len(t)],dtype=float),t.holm709,atol=1e-10)
print('complete recovery',n,'dates',x.day.nunique(),'holm',len(p))
