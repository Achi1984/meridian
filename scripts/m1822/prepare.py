from features import guard,np,pd

def read(path,**kw):
    guard()
    return pd.read_csv(path,float_precision='round_trip',**kw)

def classify(n,b,t):
    if n==1:return 'single'
    if n>3:
        if pd.isna(b):return 'missing'
        if b<=.2:return 'wave'
    if pd.isna(t):return 'missing'
    return 'cluster' if t>=.5 and round(t*n)>=2 else 'mixed'

def prepare():
    f=read('features.csv')
    e=read('../v44/events18.csv',usecols='id day c block phase L L2 S S2 gone'.split())
    q=read('../v44/events.csv',usecols=['day','c'])
    assert len(e.merge(q,on=['day','c'],validate='1:1'))==len(e)==15127
    assert (q.groupby('day').size()==f.set_index('day').N).all()
    m=read('../m1811/market.csv').query('h==24')
    l=read('../l18/liq.csv').query('h==12')
    s=read('../s18/extra.csv').query('h==24')
    u=e.merge(s,on='id',validate='1:1')
    y=u.groupby('day').agg(size=('id','size'),funding=('funding','mean'),oi=('oi','mean'),nOI=('oi','count'),b=('block','first'),phase=('phase','first'),S=('S','mean'),L=('L','mean'),S2=('S2','mean'),L2=('L2','mean')).reset_index()
    y=y.merge(f,on='day',validate='1:1').merge(m[['day','B','speed','volume','rotation','BTC','ETH','lead','stage']],on='day',validate='1:1').merge(l[['day','liq']],on='day',validate='1:1')
    assert len(y)==1465 and y['size'].sum()==15127 and (y['size']<=y.N).all()
    assert y.day.max()<='2026-11-24'
    y['group']=[classify(n,b,t) for n,b,t in zip(y.N,y.B,y.cluster)]
    y['bin']=pd.cut(y.N,[0,1,3,9,np.inf],labels=['one','two3','four9','ten'])
    flags=e.merge(y[['day','group','N']],on='day',validate='m:1')
    for g in ['single','cluster','wave']:flags[g]=flags.group==g
    flags['pause']=flags.N<=3
    guard()
    flags[['id','single','cluster','wave','pause']].astype(int).to_csv('flags',sep=' ',header=False,index=False)
    y.to_csv('daily.csv',index=False)
    print(y.groupby(['b','group']).agg(days=('N','size'),n=('size','sum')))
    print(y.groupby('b')[['N','size','nOI']].sum())
if __name__=='__main__':prepare()
