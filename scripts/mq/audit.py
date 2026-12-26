"""MQ01/02/04/05. Offline. Run from this directory on the pinned draft."""
from pathlib import Path
from itertools import combinations
from hashlib import sha256
import json, sys
from datetime import datetime, timezone
import numpy as np
import pandas as pd
from scipy.stats import norm
from scipy.optimize import minimize
from execution import gate


OUT=Path('out')
def check(ok, msg):
    if not ok:
        raise ValueError(msg)

def save(name, rows):
    pd.DataFrame(rows).to_csv(OUT/(name+'.csv'),index=False,float_format='%.10g')

def sr(x):
    sd=x.std(axis=0,ddof=1)
    check(np.all(np.isfinite(sd) & (sd>0)), 'undefined dispersion')
    return x.mean(axis=0)/sd

def dsr(x,n,var):
    check(len(x)>=4 and n>=2 and np.isfinite(var) and var>=0,'invalid DSR')
    gamma=np.euler_gamma
    hurdle=np.sqrt(var)*((1-gamma)*norm.isf(1/n)+gamma*norm.isf(1/(n*np.e)))
    z=(x-x.mean())/x.std()
    r=sr(x)
    return norm.cdf((r-hurdle)*np.sqrt(len(x)-1)/
                    np.sqrt(1-(z**3).mean()*r+((z**4).mean()-1)*r*r/4))

def purge(test):
    return ~np.convolve(test.astype(int),np.ones(3),mode='same').astype(bool)

def cscv(x):
    blocks=np.array_split(np.arange(len(x)),8)
    losses=[]
    for group in combinations(blocks,4):
        test=np.zeros(len(x),bool)
        test[np.concatenate(group)]=True
        train=purge(test)
        a,b=sr(x[train]),sr(x[test])
        losses.append(np.mean(b[a==a.max()]<=np.median(b)))
    return np.mean(losses)

def weights(x):
    cov=np.cov(x.T)
    cov=(cov+np.diag(cov.diagonal()))/2
    cov/=np.trace(cov)
    inv=1/np.sqrt(cov.diagonal())
    eq=np.ones(3)/3
    opt=minimize(lambda w:w@cov@w,eq,method='SLSQP',bounds=[(0,1)]*3,
                 constraints={'type':'eq','fun':lambda w:w.sum()-1},tol=1e-12)
    check(opt.success,'allocation')
    return {'equal':eq,'inverse':inv/inv.sum(),'minvar':opt.x}

def history(path):
    gate()
    q=pd.read_csv(path/'sums.csv',parse_dates=['week'])
    o=pd.read_csv(path/'overview.csv').set_index(['b','s','c','mode'])
    check(q.b.isin([0,1]).all() and q.phase.isin([1,2,3]).all() and
          not q.duplicated(['b','week','phase']).any() and
          np.isfinite(q.drop(columns='week')).all().all(),'bad input')
    rows=[]; portfolios=[]; stats=[]
    for side,label in [(-1,'S'),(1,'L')]:
        for cost in [1,2]:
            cols=[label+('2' if cost==2 else '')+'_'+i for i in 'AGU']
            for b,(start,end) in enumerate([('2021-11-29','2023-12-25'),('2024-01-01','2026-11-30')]):
                cal=pd.date_range(start,end,freq='W-MON')
                part=q[q.b==b]
                check(part.week.isin(cal).all(),'outside locked calendar')
                x=part.groupby('week')[cols].sum().reindex(cal,fill_value=0).to_numpy()/1000
                half=len(x)//2
                pick=sr(x[:half-1]).argmax()
                stats.append([b,label,cost,cscv(x),'AGU'[pick],x[half:,pick].sum()*1000,
                              np.corrcoef(x.T)[np.triu_indices(3,1)].mean()])
                var=sr(x).var(ddof=1)
                for i,m in enumerate('AGU'):
                    v=x[:,i]*1000
                    ref=o.loc[b,side,cost,m]
                    no5=v.sum()-np.sort(v.clip(min=0))[-5:].sum()
                    check(np.allclose([v.sum(),no5],[ref.net,ref.no5],atol=1e-6,rtol=0),'weekly mismatch')
                    rows.append([b,label,cost,m,v.sum(),ref.dd,no5,ref.no10,ref.both,
                                 dsr(v,3,var),dsr(v,100,var)])
                if b==0:
                    fixed=weights(x)
                else:
                    for name,w in fixed.items():
                        v=x@w*1000
                        portfolios.append([label,cost,name,*w,v.sum(),v.std(ddof=1),
                                           v.sum()-np.sort(v.clip(min=0))[-5:].sum()])
    save('accounts',pd.DataFrame(rows,columns='period side cost rule net source_dd no5 source_no10 source_both dsr3 dsr100'.split()))
    save('selection',pd.DataFrame(stats,columns='period side cost pbo_le_median first_pick second_net mean_corr'.split()))
    save('portfolio',pd.DataFrame(portfolios,columns='side cost method A G U net weekly_sd no5'.split()))

def trades(snapshot='books'):
    gate()
    books=json.loads(Path('input/'+snapshot+'.json').read_text())
    rows=[]
    def record(name,p,c,gaps,late):
        p=np.array(p)
        wins=np.sort(p[p>0])[::-1]
        rows.append([name,len(p),p.sum(),sum(c),p.sum()-sum(c),p.sum()-wins[:1].sum(),p.sum()-wins[:3].sum() if len(p)>=3 else None,gaps,late])
    for key in ['short','exception']:
        ts=books[key]
        for t in ts:
            gate(t['entryBar'],t['exitBar'],*t['unverifiedFundingHours'],
                 *(v for k,v in t.items() if k.endswith(('At','By')) and v is not None))
            check(t['entryBar']<t['exitBar'],'sequence')
        for mode in ['compound','fixed']:
            record(key+' '+mode,[t['net'][mode] for t in ts],[t['fees'][mode] for t in ts],
                   sum(bool(t['unverifiedFundingHours']) for t in ts),None)
    ts=books['wld']
    for t in ts:
        gate(*(v for k,v in t.items() if k.endswith('_ms')))
        check(t['signal_ms']<=t['entry_ms']<=t['exit_bar_ms'],'sequence')
        check(abs(t['gross']-t['slippage']-t['fees']-t['funding_paid']-t['net'])<1e-8,'WLD')
    record('WLD', [t['net'] for t in ts],[t['fees']+t['slippage'] for t in ts],None,
           sum(t['signal_observed_ms']>t['entry_ms'] for t in ts))
    p=pd.read_csv('input/paper.csv')
    gate(*p['at'].tolist())
    a=p[p.symbol=='ALGO-USDT-SWAP']
    states=json.loads(Path('input/algo.json').read_text())
    for state in states:
        gate(state['observed_until'],state['start'])
    for item in json.loads(Path('input/algo_trades.json').read_text()):
        minutes=item['minutes']
        tape=item['trades']
        state=next(s for s in states if s.get('minutes',60)==minutes)
        cost=[]
        for t in tape:
            gate(t['at'],t['exit_time'])
            check(t['exit_time']-t['at']==minutes*60000,'holding period')
            cost.append(t['entry_fee']+t['exit_fee'])
            recomputed=(t['price']-t['entry'])*t['qty']-cost[-1]-t['funding']
            check(abs(recomputed-t['net'])<1e-8,'trade')
        profits=[t['net'] for t in tape]
        check(len(tape)==state['closed'] and abs(sum(profits)-state['net'])<1e-7,'account')
        if minutes==240:
            check(abs(a.net.sum()-sum(profits))<1e-7,'paper')
        record('ALGO'+str(minutes),profits,cost,None,None)
    save('trades_'+snapshot,pd.DataFrame(rows,columns='name count net reported_cost stress_fixed_qty no1 no3 funding_gaps late_signal'.split()))
    u=pd.read_csv('input/results.csv')
    check(np.allclose(u.gross-u.cost-u.paid,u.net) and np.allclose(u.net-u.cost,u.double),'transfer')

def register(filename):
    gate()
    df=pd.read_csv(filename,sep=';',decimal=',')
    check(pd.to_datetime(df.Stand,format='%d.%m.%Y %H:%M').dt.year.lt(2027).all(),'locked')
    df['delta']=df.Ergebnis-df.Handelskosten-df.Stress_2x
    df['status']=np.select([df.delta.isna(),df.delta.abs()>2e-6],['missing','review'],'match')
    for s in json.loads(Path('input/algo.json').read_text()):
        gate(s['observed_until'],s['start'])
        a=df[df.Konto.str.endswith(s['version'])].iloc[0]
        check(abs(s['net']-a.Ergebnis)<1e-6 and s['closed']==a.Abschlüsse,'ALGO state')
    for key,s in zip(['V12.103 Maker','V12.136 Maker Kontrolle'],json.loads(Path('input/makers.json').read_text())):
        match=df.Konto==key
        check(match.sum()==1 and abs(df.loc[match,'Stress_2x'].iloc[0]-s['equity_stress']+s['initial'])<2e-6,'stress')
        df.loc[match,'status']='reserve'
    print(df.status.value_counts(),df[df.status=='review'][['Konto','delta']])
    df.to_csv('private_register.csv',index=False)

def run():
    gate()
    OUT.mkdir(exist_ok=True)
    src=Path('../m1821') if Path('../m1821').is_dir() else Path('input')
    from independent import verify
    pins=json.loads(Path('sources.json').read_text())
    for name,digest in pins.items():
        path=(src if name in ['sums.csv','overview.csv'] else Path('input'))/name
        check(sha256(path.read_bytes()).hexdigest()==digest,'unapproved input '+name)
    history(src)
    verify(src)
    trades()
    trades('update')
    for s in json.loads(Path('input/makers.json').read_text()):
        gate(s['observed_until'])
        reserve=sum(t['qty']*t['mark']*.0007 for t in s['positions'].values())
        check(abs(s['equity']-s['cost']-reserve-s['equity_stress'])<1e-8,'maker stress')
    if len(sys.argv)>1:
        register(sys.argv[1])
    paths=[src/'sums.csv',src/'overview.csv',Path('audit.py'),Path('execution.py'),Path('independent.py'),Path('crosscheck.py'),Path('sources.json')]
    paths += [Path('input')/f for f in ('algo.json','paper.csv','results.csv','books.json','update.json','makers.json','algo_trades.json')]
    paths += sorted(OUT.glob('*.csv'))
    (OUT/'manifest.json').write_text(json.dumps({p.name:sha256(p.read_bytes()).hexdigest() for p in paths},indent=2)+'\n')

if __name__=='__main__':
    gate()
    import platform, scipy
    record=dict(at=datetime.now(timezone.utc).isoformat(),protocol=2565, python=platform.python_version(), numpy=np.__version__,
                pandas=pd.__version__, scipy=scipy.__version__, rank=len(sys.argv)>1,
                trials=[3,100], blocks=8, purge_weeks=1, base="a8814be5b97d6aeae3c5ccd71ee8febce3842fb1")
    try:
        run()
        record.update(status="complete",manifest=sha256((OUT/'manifest.json').read_bytes()).hexdigest())
    except Exception as exc:
        record.update(status="failed",reason=type(exc).__name__)
        raise
    finally:
        with open("runs.jsonl","a") as log:
            log.write(json.dumps(record)+"\n")
