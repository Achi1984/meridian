"""Recheck all November signal candidates including those outside the frozen schedule."""
from strength import pd,load
p=load('btc211-220','DOTUSDT-1m-2023-11')
stamp=pd.Timestamp('2023-11-30 12:35')
def candidates(a):
    b=a.resample('15min').agg(dict(open='first',high='max',close='last',volume='sum'))
    ok=(b.high>=1.02*b.open.shift(3))&(b.close<b.open)&(b.close<=.995*b.high)&(b.volume>=1.5*b.volume.shift().rolling(96).median())
    return ok.loc[stamp.floor('15min'):]
before=candidates(p)
p.at[stamp,'volume']=28034.2
after=candidates(p)
if not before.equals(after):
    raise ValueError('schedule changed')
print(len(after),int(after.sum()))
