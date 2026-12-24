"""Historical fixed-risk portfolio, #2495. Run in scripts/m1555."""
import sys,json,csv
from pathlib import Path
import numpy as np
import pandas as pd
sys.path[:0]=['../m1550','../m1525']
from ages import inputs,START,END,save,_weekly
from run25 import interval
from run10 import archive,decode,walk,reprice
from leg55 import short
from check1555.reference import passes

def base(root,late,hour,early):
    a=inputs(root,late,hour,early)
    ids=set.intersection(*({r.coin for r,*_ in l} for l in a.values()))
    assert len(ids)==507
    rows=[row for i in [7,30] for row in a[i] if row[0].coin in ids]
    rows.sort(key=lambda x:(x[0].day,-x[0].volume,x[0].coin))
    v={}
    for i in range(8):
        with (root/f'days{i}.csv').open() as fp:
            for c,d,_,_,value in csv.reader(fp):
                if d=='missing':continue
                if d>='2026-12-01':raise ValueError(d)
                if c in ids:v[c,d]=float(value)
    features=[]
    for r,*_ in rows:
        if r.age!=7:continue
        vs=[v.get((r.coin,str((pd.Timestamp(r.day)-pd.Timedelta(days=i)).date())),np.nan) for i in range(6,1,-1)]
        eligible=bool(np.all(np.isfinite(vs)) and min(vs)>0 and vs[-1]>=np.median(vs[:4]))
        assert passes(vs)==eligible
        features.append(dict(coin=r.coin,day=r.day,median=np.median(vs[:4]),d5=vs[-1],eligible=eligible))
    save(pd.DataFrame(features),'volume')
    return rows,{x['coin'] for x in features if x['eligible']}

def extend(row,bars,rates):
    r,b,f,cl,h=row
    if len(bars)!=49 or not all(bars):return None
    a=np.asarray(bars)
    if a.shape!=(49,4) or not np.isfinite(a).all() or a.min()<=0 or a[0,0]!=r.exit:return None
    if (a[:,1]!=a.max(axis=1)).any() or (a[:,2]!=a.min(axis=1)).any():return None
    if not rates or rates[0][0]!=120 or rates[-1][0]!=168:return None
    extra=np.zeros(48)
    for (prev,*_),(t,n,rate,mark) in zip(rates,rates[1:]):
        if t-prev!=n or n<=0 or not mark or mark<=0 or not np.isfinite(mark*rate):return None
        extra[t-121]=rate*mark/r.entry
    return (r._replace(exit=a[-1,0]),np.vstack([b,a[:-1]]),np.r_[f,f[-1]+extra.cumsum()],cl,h)

def other(rows,folder,old):
    files={}
    for i in range(8):
        for c,d,b,f,ok in map(json.loads,(folder/f'bundle{i}.jsonl').read_text().splitlines()):
            assert d<'2026-11-24' and (c,d) not in files
            files[c,d]=b,f,ok
    assert len(files)==len(rows)
    previous=archive(old)
    longer=[];bn=[];ox=[];coverage=[]
    ids={c for (c,d),(_,_,v) in files.items() if v}
    for row in rows:
        r,_,_,cl,h=row
        b,f,ok=files[r.coin,r.day]
        result=extend(row,b,f)
        if result is not None:longer.append(result)
        status='not_matched'
        if r.coin in ids:
            x=ok if r.age==7 else previous[r.coin]
            assert x['coin']==r.coin
            decoded,status=decode(r,x)
            if status=='ok':
                bid,status=walk(x)
                if status=='ok':
                    order,bars,funding,*_=reprice(decoded,bid,x)
                    ox.append((r._replace(entry=order.entry,exit=order.exit),bars,funding,cl,h))
                    bn.append(row)
        coverage.append(dict(coin=r.coin,age=r.age,extended=result is not None,okx=status))
    save(pd.DataFrame(coverage),'coverage')
    return longer,bn,ox

def account(items,omit,bp,hours):
    equity=np.zeros((END-START).days*24+1)
    active={}
    trades=[]
    blocked=[]
    for r,h,pnl,m in items:
        if omit and r.day.startswith('2025'):continue
        active={c:t for c,t in active.items() if t>h}
        if r.coin in active or len(active)>=4 or 5000+equity[:h+1].sum()<(len(active)+1)*250+250*bp/10000:
            blocked.append((r.coin,r.day,r.age))
            continue
        active[r.coin]=h+len(pnl)-1
        equity[h:h+len(pnl)]+=np.diff(pnl,prepend=0.)
        trades.append(dict(coin=r.coin,day=r.day,age=r.age,slots=len(active),**m))
    z=pd.DataFrame(trades)
    eq=np.r_[5000.,5000+equity.cumsum()]
    w=_weekly(z)
    np.testing.assert_allclose(w.sum(),eq[-1]-5000,atol=1e-6)
    return z,blocked,dict(n=len(z),skipped=len(blocked),stops=(z.hour<hours).sum(),
        net=w.sum(),dd=100*(1-eq/np.maximum.accumulate(eq)).max(),ex5=w.sum()-sum(sorted(w[w>0])[-5:]))

def select(r,rule,ids):
    if rule=='D7':return r.age==7
    if rule=='D30':return r.age==30
    if rule=='volume':return r.age==7 and r.coin in ids
    if rule=='mix_filter':return r.age==30 or r.coin in ids
    return True

def study(rows,ids,scope,rules):
    ledgers={}
    runs=[]
    blocked=[]
    for rule in rules:
        hours=int(rule[1:]) if rule.startswith('H') else 120
        chosen=[x for x in rows if select(x[0],rule,ids)]
        for bp,slip in [(7,0),(14,0),(14,50)]:
            items=[(x[0],x[-1],*short(x,hours,bp,slip,rule=='tight')) for x in chosen]
            for omit in (False,True):
                z,skips,m=account(items,omit,bp,hours)
                runs.append(dict(scope=scope,rule=rule,bp=bp,slip=slip,omit=omit,**m))
                if scope=='main' and omit and slip==50 and rule=='mix_filter':
                    save(z,'stress_trades')
                    weeks=z.groupby(pd.to_datetime(z.day).dt.to_period('W-SUN').dt.start_time).net.sum().sort_values(ascending=False).reset_index()
                    weeks['removed']=(weeks.index<5)&(weeks.net>0)
                    save(weeks,'stress_weeks')
                if not omit and bp==7:
                    ledgers[rule]=z
                    blocked.extend((rule,*s) for s in skips)
    if scope=='main':
        old=pd.read_csv('../m1550/ledger_matched_short.csv').set_index('coin')
        for rule in ['D7','D30']:
            z=ledgers[rule].set_index('coin')
            assert set(z.index)==set(old[rule].dropna().index)
            np.testing.assert_allclose(z.net,old.loc[z.index,rule],atol=1e-7)
        save(pd.DataFrame(blocked,columns=['rule','coin','day','age']),'skipped')
        for rule,z in ledgers.items():save(z[['coin','day','age','hour','slots','net']],'ledger_'+rule)
    t=pd.DataFrame(runs)
    out=t.query('bp==7 and not omit').set_index('rule')[['scope','n','skipped','stops','net','dd','ex5']].copy()
    for col,test,metric in [('double','bp==14 and slip==0 and not omit','net'),
        ('ex2025','omit and bp==7','net'),('stress','omit and slip==50','ex5')]:
        out[col]=t.query(test).set_index('rule')[metric]
    comparisons=[]
    for k,z in ledgers.items():
        ref='H120' if scope=='duration' else {'volume':'D7','mix':'D30','mix_filter':'mix','tight':'mix'}.get(k)
        if ref and ref!=k:
            comparisons.append(dict(scope=scope,rule=k,base=ref,**interval(ledgers[ref],z,scope=='main' and k in ('volume','mix'))))
    z=pd.concat([v.assign(rule=k) for k,v in ledgers.items()])
    stats=z.groupby(['rule','age']).net.agg(n='size',net='sum').reset_index().assign(scope=scope)
    years=z.groupby(['rule',z.day.str[:4].rename('year')]).net.agg(n='size',net='sum').reset_index().assign(scope=scope)
    return t,out.reset_index(),pd.DataFrame(comparisons),stats,years

def run(root,late,hour,early,folder=None,old=None):
    rows,ids=base(root,late,hour,early)
    rules=['D7','volume','D30','mix','mix_filter']
    tables=[study(rows,ids,'main',rules+['tight'])]
    if folder:
        longer,bn,ox=other(rows,folder,old)
        tables.extend([study(longer,ids,'duration',['H24','H48','H72','H120','H168']),
            study(bn,ids,'binance',rules),study(ox,ids,'okx',rules)])
    for name,batches in zip(['runs','summary','comparisons','contributions','years'],zip(*tables)):
        x=pd.concat(batches)
        save(x,name)
        if name=='summary':print(x.round(2).to_string(index=False))
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
