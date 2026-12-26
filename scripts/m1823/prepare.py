from context23 import guard,np,pd
def read(path,**kw):
    guard()
    return pd.read_csv(path,float_precision='round_trip',**kw)
def build():
    q=read('context.csv')
    e=read('../v44/events18.csv',usecols='id day c block phase band gone S S2'.split())
    b=read('../v44/beta.csv',usecols='day c solo1 solo2'.split()).rename_axis('id').reset_index()
    u=e.merge(q,on=['day','id'],validate='1:1').merge(b,on=['id','day','c'],validate='1:1').merge(read('anchor.csv'),on='day',validate='m:1')
    assert len(u)==15127 and u.day.max()<='2026-11-24'
    u['yes']=(u.lead>0).astype(int)
    cols='id yes solo1 solo2 btc_fee eth_fee'.split()
    assert np.isfinite(u[cols]).all().all()
    guard();u[cols].to_csv('flags',sep=' ',header=False,index=False)
    return u
if __name__=='__main__':print(build()[['solo1','solo2']].describe())
