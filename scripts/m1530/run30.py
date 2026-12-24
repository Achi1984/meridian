"""Offline D30 follow-up #2480. Run in scripts/m1530."""
import sys,json,csv
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import pandas as pd
sys.path.insert(0,'../m1525')
from run25 import START,END,interval,replay,save,_weekly
from run10 import archive,decode,walk,reprice
from run20 import leg
from partial import partial
from check1530.reference import rising

def ratio(a,b):
    if all(x is not None and np.isfinite(x) and x>0 for x in (a,b)):
        return a/b-1
    return np.nan

def inputs(root,raw,metrics):
    f=pd.read_csv('../m1515/features.csv').query('book and down').set_index('coin')
    panel=pd.concat([pd.read_csv(x) for x in Path('../m1485').glob('panel????.csv')])
    panel=panel.query("age==30 and status=='ok'").set_index('coin')
    vols={}
    data=archive(raw)
    rows=[]
    for i in range(8):
        with (root/f'days{i}.csv').open() as fp:
            for c,d,o,cl,v,*_ in csv.reader(fp):
                if d=='missing':continue
                if d>='2026-12-01':raise ValueError(d)
                if c in f.index:vols[c,d]=float(v)
    for i in range(8):
        for line in (metrics/f'metrics{i}.jsonl').read_text().splitlines():
            c,d,parts,depth=json.loads(line)
            t=pd.Timestamp(d)
            assert f.loc[c].day==d==panel.loc[c].day and START<=t and t+pd.Timedelta(days=5)<END
            history={k:v for part in parts if part for k,v in part.items()}
            oi={h:history.get(str(t+pd.Timedelta(hours=h,minutes=-15))) for h in range(-72,120)}
            changes={h:ratio(oi[0],oi[-h]) for h in (6,24,72)}
            for h,x in changes.items():
                assert rising(history,d,h)==(None if np.isnan(x) else bool(x>0))
            v=[vols.get((c,str((t-pd.Timedelta(days=j)).date()))) for j in range(1,7)]
            vr=ratio(v[0],np.median(v[1:])) if all(v) else np.nan
            dr=ratio(panel.loc[c].depth,np.median(depth)) if all(depth) else np.nan
            obj=data[c]
            row,status=decode(SimpleNamespace(day=d,coin=c),obj)
            bid,reason=walk(obj)
            assert status==reason=='ok'
            book=reprice(row,bid,obj)
            opens=book[1][:,0]
            warnings={'price':[],'cover':[],'alert':[]}
            complete=0
            for h in range(3,120):
                if h>=4 and np.isfinite(ratio(oi[h],oi[h-3])):complete+=1
                if 20*opens[h]<21*opens[h-3]:continue
                warnings['price'].append(h)
                if h<4 or not ratio(oi[h],oi[h-3])<0:continue
                warnings['cover'].append(h)
                rate=[x[2] for x in obj['rates'] if x[0]*60000+x[1]<=h*3600000][-1]
                if rate<=0:warnings['alert'].append(h)
            rows.append(dict(group='same' if f.loc[c].lag==0 else 'other',coin=c,day=d,
                volume=panel.loc[c].volume,oi6=changes[6],oi24=changes[24],oi72=changes[72],
                prior=panel.loc[c].oi,vol_delta=vr,depth_delta=dr,complete=complete,
                book=book,warnings=warnings))
    assert len(rows)==len(set(r['coin'] for r in rows))==112
    return sorted(rows,key=lambda r:(r['day'],-r['volume'],r['coin']))

def custom(row,at,bp,slip):
    curve,m=leg(row,-1,bp,slip)
    if at>=120 or m['hour']<at:
        return curve,m,'stop' if m['hour']<120 else 'expiry'
    order,bars,f,*_=row
    x=bars[at,0]/order.entry
    fee=bp/10000
    if m['hour']==at and (x>=1.10 or 1-x+f[at]-fee*(1+x)<=-.10):
        return curve,m,'stop'
    m=dict(hour=at,price=250*(1-x),credit=250*f[at],fees=250*fee*(1+x))
    m['net']=m['price']+m['credit']-m['fees']
    return np.r_[curve[:at],m['net']],m,'warning'

def trade(r,rule,bp,slip):
    joint=r['oi24']>0 and r['oi72']>0
    liquid=r['vol_delta']>=0 and r['depth_delta']>=0
    passed=dict(oi6=r['oi6']>0,oi24=r['oi24']>0,oi72=r['oi72']>0,
                prior=r['prior']>0,joint=joint,liquid=liquid,full=joint and liquid)
    if not passed.get(rule,True):return None
    signals=r['warnings'].get('alert' if rule=='full' else rule,[])
    at=signals[0]+1 if signals else 120
    def execute(row,kind,bp,slip):
        if kind=='target':return replay(row,kind,bp,slip)
        return custom(row,at,bp,slip)
    if rule in ('half','full'):
        return partial(r['book'],'squeeze' if rule=='full' else 'hold',bp,slip,execute)
    return custom(r['book'],at,bp,slip)

def account(rows,rule,bp,slip,omit):
    book=np.zeros((END-START).days*24+1)
    occupied=[]
    trades=[]
    for r in rows:
        if omit and r['day'].startswith('2025'):continue
        outcome=trade(r,rule,bp,slip)
        if outcome is None:continue
        h=(pd.Timestamp(r['day'])-START).days*24
        occupied=[t for t in occupied if t>h]
        if len(occupied)>=4 or 5000+book[:h+1].sum()<(len(occupied)+1)*250+250*bp/10000:continue
        pnl,m,why=outcome
        occupied.append(h+len(pnl)-1)
        book[h:h+len(pnl)]+=np.diff(pnl,prepend=0.)
        trades.append(dict(group=rows[0]['group'],rule=rule,coin=r['coin'],day=r['day'],reason=why,**m))
    z=pd.DataFrame(trades,columns='group rule coin day reason hour price credit fees net'.split())
    eq=np.r_[5000.,5000+book.cumsum()]
    w=_weekly(z)
    np.testing.assert_allclose(w.sum(),eq[-1]-5000,atol=1e-7)
    return z,dict(group=rows[0]['group'],rule=rule,bp=bp,slip=slip,omit=omit,n=len(z),net=w.sum(),
        dd=100*(1-eq/np.maximum.accumulate(eq)).max(),ex5=w.sum()-sum(sorted(w[w>0])[-5:]))

def run(rows):
    ledgers={}
    runs=[]
    diagnostics=[]
    signals=[]
    for group in ('same','other'):
        selected=[r for r in rows if r['group']==group]
        for rule in 'down prior oi6 oi24 oi72 joint price cover alert liquid half full'.split():
            for omit in [False,True]:
                for bp,slip in [(7,0),(14,0),(14,50)]:
                    z,res=account(selected,rule,bp,slip,omit)
                    runs.append(res)
                    if bp==7 and not omit:ledgers[group,rule]=z
        base=ledgers[group,'down'].set_index('coin')
        for r in selected:
            rec={k:v for k,v in r.items() if k not in ('book','warnings')}
            t=base.loc[r['coin'],'hour']
            for k,events in r['warnings'].items():
                h=next((x for x in events if x<t),None)
                rec[k]=h
                if h is not None:
                    diagnostics.append(dict(group=group,coin=r['coin'],rule=k,h=h,eligible=h<=108,
                        stopped=t<120 and t<h+12,base_exit=t))
            signals.append(rec)
    save(pd.DataFrame(signals),'signals')
    save(pd.DataFrame(diagnostics),'warnings')
    tab=pd.DataFrame(runs)
    old=pd.read_csv('../m1525/runs.csv')
    for rule,prev in [('down','down'),('prior','oi'),('price','squeeze')]:
        cols=['net','dd','ex5']
        np.testing.assert_allclose(tab[(tab.group=='same')&(tab.rule==rule)][cols],old[old.rule==prev][cols],atol=1e-7)
    save(tab,'runs')
    save(pd.concat(ledgers.values()),'trades')
    out=tab.query('bp==7 and not omit').set_index(['group','rule'])[['n','net','dd','ex5']].copy()
    for col,test,metric in [('double','bp==14 and slip==0 and not omit','net'),
        ('ex2025','omit and bp==7','net'),('stress','omit and slip==50','ex5')]:
        out[col]=tab.query(test).set_index(['group','rule'])[metric]
    for (g,k),z in ledgers.items():
        for name,value in interval(ledgers[g,'down'],z,k in ('joint','alert')).items():
            out.loc[(g,k),name]=value
    save(out.reset_index(),'summary')
    print(out.round(2).to_string())

if __name__=='__main__':run(inputs(*map(Path,sys.argv[1:])))
