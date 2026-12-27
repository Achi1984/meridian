from prepare import load,COINS,ERAS,STEP
import pandas as pd
import numpy as np
from collections import defaultdict
import shortref

CAP=1000/6


def settle(a,b,events):
    # Per unit of base. Sign is from the perspective of a short.
    normal=bad=0.
    n=0
    for t,r,m in events:
        if a<=t<b:
            normal+=r*m
            n+=1
        if abs(t-a)<=60000 or abs(t-b)<=60000:
            bad+=min(0,r*m)
        elif a<=t<b:
            bad+=r*m
    return normal,bad,n


def simulate(signal,frame,funding,marks,bp,delay):
    ts=funding.index.asi8//1000000
    rates=funding.rate.values
    mark=marks.open.reindex(funding.index.floor('15min')).values
    assert np.isfinite(mark).all()
    fee=bp/10000
    ledger=[]
    eq=np.zeros(len(frame))
    cash=badcash=CAP
    free=0
    for t in signal:
        i=frame.index.get_loc(t)+delay//15
        j=i+4
        if j>=len(frame): raise ValueError('end')
        assert i>=free
        a=frame.index[i].value//1000000
        b=a+4*STEP
        x,y=np.searchsorted(ts,[a-60000,b+60001])
        ev=list(zip(ts[x:y],rates[x:y],mark[x:y]))
        f,stress,n=settle(a,b,ev)
        entry=frame.open.iat[i]
        exit=frame.open.iat[j]
        size=cash/entry/(1+fee)
        gross=size*(entry-exit)
        cost=size*(entry+exit)*fee
        net=gross-cost+size*f
        ref=shortref.pnl(cash,entry,exit,bp,a,b,ev)
        assert abs(net-ref)<1e-8
        badcash*=1+((entry-exit)-fee*(entry+exit)+stress)/(entry*(1+fee))
        eq[free:i]=cash
        for k in range(i,j):
            settled=sum(m*r for u,r,m in ev if a<=u<a+(k-i+1)*STEP)
            eq[k]=cash+size*(entry*(1-fee)-frame.close.iat[k]+settled)
            assert cash+size*(entry*(1-fee)-frame.high.iat[k]+min(settled,0))>0
        cash+=net
        assert min(cash,badcash)>0
        free=j
        ledger.append((t,frame.index[i],frame.index[j],entry,exit,size,gross,cost,n,size*f,net))
    eq[free:]=cash
    return eq,badcash,ledger


def score(eq,bad,rows,capital):
    weeks=defaultdict(float)
    arr=np.array([r[-5:] for r in rows],dtype=float).reshape(-1,5)
    for r in rows:
        weeks[r[2].strftime('%G-%V')]+=r[-1]
    gross,cost,n,funding,net=arr.sum(axis=0)
    assert abs(net-eq[-1]+capital)<1e-6 and abs(gross-cost+funding-net)<1e-6
    def drop(seq):
        return net-sum(sorted([v for v in seq if v>0],reverse=True)[:5])
    dd=(1-eq/np.maximum.accumulate(np.maximum(eq,capital))).max()*100
    return [len(rows),gross,cost,int(n),funding,net,bad-capital,dd,drop(arr[:,-1]),drop(weeks.values())]


def run():
    signals=pd.read_csv('events.csv',parse_dates=['signal'])
    manifest=[]
    results=[]
    trades=[]
    pool={}
    for coin in COINS:
        frame,fund,marks=[load(k,coin,manifest) for k in ('perp','fund','mark')]

        from sources import markday
        import io,zipfile,subprocess
        for date in sorted(set(frame.index[frame.open.isna()].strftime('%Y-%m-%d'))):
            raw,digest=markday(coin,date,'perp')
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                skip=int(not z.read(z.namelist()[0])[:1].isdigit())
            daily=pd.read_csv(io.BytesIO(raw),compression='zip',skiprows=skip,header=None,usecols=[0,1,2,4,7])
            daily.columns=['t','open','high','close','volume']
            daily.index=pd.to_datetime(daily.pop('t'),unit='ms')
            assert daily.index.equals(pd.date_range(date,periods=96,freq='15min'))
            frame=frame.fillna(daily)
            manifest.append(('perp-day',coin,date,digest))
        assert not frame.isna().any().any()
        for date in sorted(set(marks.index[marks.open.isna()].strftime('%Y-%m-%d'))):
            try:
                raw,digest=markday(coin,date)
            except subprocess.CalledProcessError:
                continue
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                skip=int(not z.read(z.namelist()[0])[:1].isdigit())
            daily=pd.read_csv(io.BytesIO(raw),compression='zip',skiprows=skip,header=None,usecols=[0,1])
            daily.index=pd.to_datetime(daily[0],unit='ms')
            assert (daily.index.strftime('%Y-%m-%d')==date).all()
            marks['open']=marks.open.fillna(daily[1])
            manifest.append(('daily',coin,date,digest))
        missing=fund.index.floor('15min')
        proxy=missing[marks.open.reindex(missing).isna()]
        print('funding proxy timestamps',coin,proxy.tolist(),flush=True)
        marks['open']=marks.open.fillna(frame.open)
        print(coin,len(fund),flush=True)
        for era,(start,end) in ERAS.items():
            df=frame.loc[(frame.index>=start)&(frame.index<end)]
            sample=signals[(signals.coin==coin)&(signals.era==era)]
            for group,events in [('failed',sample[sample.failed]),('held',sample[~sample.failed]),('all',sample)]:
                for bp,delay in [(7,15),(14,15),(14,60)]:
                    key=era,group,bp,delay
                    eq,bad,rows=simulate(events.signal,df,fund,marks,bp,delay)
                    results.append((*key,coin,*score(eq,bad,rows,CAP)))
                    trades.extend((*key,coin,*r) for r in rows)
                    if key not in pool:
                        pool[key]=[np.zeros(len(df)),0.,[]]
                    pool[key][0]+=eq
                    pool[key][1]+=bad
                    pool[key][2].extend(rows)
    for key,vals in pool.items():
        results.append((*key,'Mix',*score(*vals,1000)))
    cols='era group bp delay coin '
    df=pd.DataFrame(results,columns=(cols+'n gross costs payments funding net adverse dd_pct no5 no5weeks').split())
    df.to_csv('scores.csv',index=False,float_format='%.8f')
    j=pd.DataFrame(trades,columns=(cols+'signal entry exit sell cover qty gross cost payments funding net').split())
    j.to_csv('journal.csv',index=False)
    j[j.group=='failed'].to_csv('failed.csv',index=False)
    pd.DataFrame(manifest,columns=['kind','coin','month','sha256']).to_csv('manifest.csv',index=False)
    mix=df[df.coin=='Mix']
    candidate=mix[mix.group=='failed']
    p=mix[mix.bp==14].pivot(index=['era','delay'],columns='group',values='net')
    print('screen',bool((candidate.n>=30).all() and (candidate[['net','adverse','no5','no5weeks']]>0).all().all()
          and (p.failed>p[['held','all']].max(axis=1)).all()))


if __name__=='__main__':
    run()
