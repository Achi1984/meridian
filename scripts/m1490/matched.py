"""Post-hoc attribution. Freeze original raw admissions, never refill a slot."""
from run90 import inputs,simulate,path,eligible,Path,sys,pd

def matched(rows):
    base,_=simulate(rows,'raw')
    selected=set(zip(base.coin,base.day))
    data=[]
    for r,b,f in rows:
        if (r.coin,r.day) in selected:
            gross,ratio,t,_=path(r,b,f,-1,True)
            data.append(dict(coin=r.coin,day=r.day,stop_net=gross[-1]-.7*(1+ratio),trigger=t<120))
    x=base.merge(pd.DataFrame(data),on=['coin','day'],validate='one_to_one')
    assert len(x)==len(base)
    x['delta']=x.stop_net-x.net
    x.groupby('trigger').agg(n=('net','size'),raw=('net','sum'),protected=('stop_net','sum'),
        change=('delta','sum'),improved=('delta',lambda v:(v>1e-8).sum())).to_csv('matched.csv',float_format='%.6f')
    a=[]
    for rule in ['momentum','pause','aligned']:
        returns=[]
        for r,b,f in rows:
            side=eligible(r,rule)
            if side:
                ratio=r.exit/r.entry
                returns.append(side*(100*(ratio-1)-r.paid)-.07*(1+ratio))
        a.append(dict(rule=rule,n=len(returns),total=sum(returns)))
    pd.DataFrame(a).to_csv('events.csv',index=False,float_format='%.6f')

if __name__=='__main__':
    matched(inputs(*map(Path,sys.argv[1:])))
