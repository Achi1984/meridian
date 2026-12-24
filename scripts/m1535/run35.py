"""Offline replay of #2483. No network or execution interfaces."""
import sys,json
from pathlib import Path
import numpy as np
import pandas as pd
from long35 import long_leg
sys.path.insert(0,'../m1530')
from run30 import inputs,custom,START,END,interval,save,_weekly
from check1535.reference import cohort

def timing():
    z=pd.read_csv('../m1530/trades.csv')
    b=z.query("rule=='down'").copy()
    a=z.query("rule=='alert'").set_index('coin')
    b['delta']=b.coin.map(a.net)-b.net
    b['stop']=b.reason=='stop'
    c=pd.read_csv('../m1510/calendar.csv').set_index('coin')
    b['bucket']=[cohort(c.loc[x].bn_start,c.loc[x].launch) for x in b.coin]
    assert ((b.bucket=='same')==(b.group=='same')).all()
    b['year']=b.day.str[:4]
    b['week']=pd.to_datetime(b.day).dt.to_period('W-SUN').dt.start_time.dt.strftime('%Y-%m-%d')
    common=set.intersection(*(set(g.year) for _,g in b.groupby('bucket')))
    records=[]
    for k,g in b.groupby('bucket'):
        for period,d in [('all',g),('common',g[g.year.isin(common)]),*g.groupby('year')]:
            w=d.groupby('week').delta.sum()
            records.append(dict(bucket=k,period=period,n=len(d),stops=d.stop.sum(),changed=(d.delta.abs()>1e-6).sum(),
                price=d.price.sum(),funding=d.credit.sum(),fees=d.fees.sum(),net=d.net.sum(),
                delta=d.delta.sum(),best_week=w.idxmax(),without_best=d.delta.sum()-w.max()))
    save(pd.DataFrame(records),'timing')
    save(b,'attribution')

def simulate(rows,rule,bp,slip,omit):
    book=np.zeros((END-START).days*24+1)
    occupied=[]
    trades=[]
    queue=[]
    for r in rows:
        at=r['at']
        if rule in ('long','confirmed'):
            if at>108 or (rule=='confirmed' and not r['confirmed']):continue
            shift=at
        else:shift=0
        day=pd.Timestamp(r['day'])+pd.Timedelta(hours=shift)
        if omit and day.year==2025:continue
        queue.append((day,-r['volume'],r['coin'],r))
    for day,_,coin,r in sorted(queue):
        h=int((day-START).total_seconds()//3600)
        occupied=[t for t in occupied if t>h]
        if len(occupied)>=4 or 5000+book[:h+1].sum()<(len(occupied)+1)*250+250*bp/10000:continue
        if rule in ('long','confirmed'):
            pnl,m,why=long_leg(r['book'],r['at'],bp,slip)
        elif rule=='half':
            base,b,why=custom(r['book'],120,bp,slip)
            early,e,action=custom(r['book'],r['at'],bp,slip)
            pnl=(base+np.pad(early,(0,len(base)-len(early)),mode='edge'))/2
            m={k:(b[k]+e[k])/2 for k in ('price','credit','fees','net')}
            m['hour']=b['hour']
            if action=='warning':why='half+'+why
        else:
            pnl,m,why=custom(r['book'],r['at'] if rule=='alert' else 120,bp,slip)
        occupied.append(h+len(pnl)-1)
        book[h:h+len(pnl)]+=np.diff(pnl,prepend=0.)
        trades.append(dict(group=r['group'],rule=rule,coin=coin,day=str(day.date()),utc=day.hour,reason=why,**m))
    z=pd.DataFrame(trades,columns='group rule coin day utc reason hour price credit fees net'.split())
    eq=np.r_[5000.,5000+book.cumsum()]
    w=_weekly(z)
    np.testing.assert_allclose(w.sum(),eq[-1]-5000,atol=1e-7)
    return z,dict(group=rows[0]['group'],rule=rule,bp=bp,slip=slip,omit=omit,n=len(z),net=w.sum(),
        dd=100*(1-eq/np.maximum.accumulate(eq)).max(),ex5=w.sum()-sum(sorted(w[w>0])[-5:]))

def run(rows,evidence):
    timing()
    alerts=pd.read_csv('../m1530/signals.csv').set_index('coin').alert.dropna()
    for r in rows:
        r['at']=int(alerts.get(r['coin'],119))+1
        r['confirmed']=r['coin'] in evidence
    runs=[]
    ledgers={}
    for group in ('same','other'):
        selected=[r for r in rows if r['group']==group]
        for rule in ('down','alert','half','long','confirmed'):
            for omit in [False,True]:
                for bp,slip in [(7,0),(14,0),(14,50)]:
                    z,res=simulate(selected,rule,bp,slip,omit)
                    runs.append(res)
                    if bp==7 and not omit:ledgers[group,rule]=z
    tab=pd.DataFrame(runs)
    old=pd.read_csv('../m1530/runs.csv')
    cols=['net','dd','ex5']
    np.testing.assert_allclose(tab[tab.rule.isin(['down','alert'])][cols],old[old.rule.isin(['down','alert'])][cols],atol=1e-7)
    save(tab,'runs')
    save(pd.concat([z for z in ledgers.values() if len(z)]),'trades')
    out=tab.query('bp==7 and not omit').set_index(['group','rule'])[['n','net','dd','ex5']].copy()
    for col,test,metric in [('double','bp==14 and slip==0 and not omit','net'),
        ('ex2025','omit and bp==7','net'),('stress','omit and slip==50','ex5')]:
        out[col]=tab.query(test).set_index(['group','rule'])[metric]
    for (g,k),z in ledgers.items():
        if not len(z):continue
        ref=pd.DataFrame() if k in ('long','confirmed') else ledgers[g,'down']
        for name,value in interval(ref,z,False).items():out.loc[(g,k),name]=value
    save(out.reset_index(),'summary')
    print(out.round(3).to_string())

def validate(records,c,t):
    """Count observed BUY reports. Confirmation also requires receipt before t."""
    counts=[]
    known=0
    for offsets in (range(-3,0),range(0,3)):
        found=0
        available=0
        for offset in offsets:
            hour=t+pd.Timedelta(hours=offset)
            raw=records.get((c,hour))
            if not isinstance(raw,list):continue
            available+=1
            for event,received,side in raw:
                ts=pd.Timestamp(event,unit='ms',tz='UTC')
                rx=pd.Timestamp(received,unit='ns',tz='UTC')
                if side!='BUY':continue
                if t-pd.Timedelta(hours=3)<=ts<t and offset<0:
                    found+=1
                    if rx<t:known+=1
                elif t<=ts<t+pd.Timedelta(hours=3) and offset>=0:
                    found+=1
        counts.extend([available,found if available else None])
    return dict(pre_hours=counts[0],pre_buy=counts[1],post_hours=counts[2],post_buy=counts[3],
                known=known if counts[0] else None,confirmed=known>0)

def audit(folder):
    records={}
    log=[]
    for src,c,date,data in map(json.loads,(folder/'liq0.jsonl').read_text().splitlines()):
        if src=='hft':records[c,pd.Timestamp(date)]=data
        elif isinstance(data,list):raise ValueError('review new direct source')
        log.append(dict(source=src,coin=c,utc=date,status='read' if isinstance(data,list) else data))
    save(pd.DataFrame(log),'coverage')
    rows=[]
    for c,d,h in pd.read_csv('jobs.csv').itertuples(index=False,name=None):
        t=pd.Timestamp(d,tz='UTC')+pd.Timedelta(hours=h)
        assert t<pd.Timestamp(END,tz='UTC')
        rows.append(dict(coin=c,utc=t,**validate(records,c,t)))
    z=pd.DataFrame(rows)
    save(z,'validation')
    return set(z[z.confirmed].coin)

if __name__=='__main__':
    root,book,metrics,liq=map(Path,sys.argv[1:])
    run(inputs(root,book,metrics),audit(liq))
