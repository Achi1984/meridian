import pandas as pd,numpy as np
a=pd.read_csv('audit/audit.csv')
b=pd.read_csv('Journal.csv').query("mode=='JB02'").reset_index(drop=True)
print(len(a),len(b))
for k in a.columns:
 if k=='sign':assert (a.sign==b.side.map({'Long':1,'Short':-1})).all()
 elif a[k].dtype=='object':assert (a[k]==b[k]).all(),k
 else:np.testing.assert_allclose(a[k],b[k],atol=1e-8)
print("JB02 matched")
