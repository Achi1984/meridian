"""One signal, three independent positions. Times are UTC bar indices."""
from decimal import Decimal
from math import isclose
from inputs300 import BAR,ORIGIN
from run import flags,trade

ARMS=('follow','secure','reverse')
COSTS=(7,14,21)

def eligible(data,k,d):
    bars,btc,oi=data['bars'],data['btc'],data['oi']
    if not all(x and x[4]>0 for x in (bars[k],bars[k+1],btc[k+1],btc[k-95])):
        raise ValueError(('missing input',k))
    falling,fading=flags(d,*bars[k][4:6],*bars[k+1][4:6],oi[k],oi[k+1])
    return falling and fading,btc[k+1][3]>btc[k-95][3]

def exit_price(bars,j,d,secure):
    p=bars[j][0]
    target=p*(1+d*.025)
    trigger=float(Decimal(str(p))*(1000+d*15)/1000)
    stop=p*(1-d*.015)
    armed=False
    for i in range(j,len(bars)):
        if not bars[i] or bars[i][4]<=0:
            raise ValueError(('missing market',i))
        o,h,l=bars[i][:3]
        bad,good=(l,h) if d==1 else (h,l)
        if i>j and d*(o-stop)<=0:
            return i,o,'gap',armed
        if i>j and d*(o-target)>=0:
            return i,target,'tp',armed
        if d*(bad-stop)<=0:
            return i,stop,'lock' if armed else 'sl',armed
        if d*(good-target)>=0:
            return i,target,'tp',armed
        if secure and not armed and d*(good-trigger)>=0:
            armed=True
            stop=float(Decimal(str(p))*(1000+d*5)/1000)
    raise ValueError(('open at data end',j))

def simulate(data,j,side,arm):
    if arm not in ARMS or side not in (-1,1):raise ValueError('bad arm or side')
    d=-side if arm=='reverse' else side
    bars,rates,gaps=data['bars'],data['rates'],data['gaps']
    p=bars[j][0]
    last,q,status,armed=exit_price(bars,j,d,arm=='secure')
    if any(j<t<=last for t in gaps):raise ValueError('missing funding')
    carry=[(bars[t][0],rates[t]) for t in range(j+1,last+1) if t in rates]
    gross=d*(q-p-sum(o*x for o,x in carry))/p
    returns=[(gross-bp*.0001*(1+q/p))*2/3 for bp in COSTS]
    if arm!='secure':
        idx,why,r,z=trade(bars,rates,gaps,j,len(bars),d)
        assert idx==last and why==status and isclose(r,returns[0],abs_tol=1e-12) and isclose(z,returns[1],abs_tol=1e-12)
    return dict(last=last,side=d,price=q,status=status,armed=armed,net=returns)

def cast(data):
    for k in ('oi','rates'):
        data[k]={int(i):v for i,v in data[k].items()}
    data['gaps']=set(data['gaps'])
    return data

def candidate(data,k,d,optional):
    return dict(j=k+2,optional=optional,d=d,
                **{arm:simulate(data,k+2,d,arm) for arm in ARMS})
