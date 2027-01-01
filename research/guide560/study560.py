"""Offline summaries. Model costs in bp per side, no trading connections."""
from math import fsum
from collections import defaultdict
from prepare560 import inputs,ROOT,read,stamp
from study510 import scale,lanes,table,pnl,year


def panels():
    refs=read(ROOT/'guide410/trend.csv')
    changes=read('changes.csv')
    def key(r):
        return r['coin'],int(r['start'])
    for p in ('Alt','Transfer'):
        old={key(r):r for r in refs if r['panel']==p and r['replay']=='1'}
        new=old.copy()
        screen=old.copy()
        for r in changes:
            if r['panel']!=p:
                continue
            k=key(r)
            if r['action']=='veto':
                if int(r['end_or_old']):
                    del screen[k]
            elif r['action']=='remove':
                assert new.pop(k)['net']==r['net']
            else:
                assert r['action']=='add' and k not in old
                new[k]=dict(r,end=r['end_or_old'],side=r['side_or_new'])
        yield p,old,screen,new


def gt():
    for j,(p,old,screen,new) in enumerate(panels()):
        basic=list(old.values())
        after=list(new.values())
        groups=[('Basis',basic,basic),('Streichen',list(screen.values()),basic),('Neu',after,basic),
                ('Entfallen',[old[k] for k in old.keys()-new.keys()],[]),
                ('Nachgerückt',[new[k] for k in new.keys()-old.keys()],[])]
        for label,k,v in [('Long','side','1'),('Short','side','-1')]+[(y,'year',y) for y in ('2024','2025','2026')]:
            groups.append((label,[r for r in after if r[k]==v],[r for r in basic if r[k]==v]))
        for i,(tag,g,ref) in enumerate(groups):
            vals=[float(r['net']) for r in g]
            fast=sum(int(r['fast']) for r in g)
            yield [f'GT{211+10*j+i}',p,tag,len(g),fast,100*fast/len(g) if g else '-',
                   fsum(vals),fsum(float(r['stress']) for r in g),fsum(sorted(vals)[:-3]),
                   fsum(vals)-fsum(float(r['net']) for r in ref) if ref else '-']


def wld():
    data=defaultdict(list)
    for r in read('wld.csv'):
        item={k:int(r[k]) for k in ('year','start','end','side','regime')}
        item.update(cut=0,**{k:float(r[k]) for k in ('entry','exit','funding','size')})
        for mode in r['modes'].split('+'):
            data[mode].append(item)
    return data


def lf():
    data=wld()
    for j,(name,phase) in enumerate([('Alle',None),('Ab',-1),('Neutral',0),('Auf',1)]):
        for i,k in enumerate(('base','flat','lock','phase','longer')):
            g=[r for r in data[k] if phase is None or r['regime']==phase]
            v=[pnl(r,'Basis',r['size']) for r in g]
            byyear=[fsum(x for r,x in zip(g,v) if r['year']==y) for y in (2024,2025,2026)]
            if i==0:
                basis=fsum(v)
            yield [f'LF{171+j*5+i}',name,k,len(g),*byyear,fsum(v),fsum(v)-basis,
                   fsum(pnl(r,'Basis',r['size'],stress=2) for r in g),fsum(sorted(v)[:-3])]


def split(r,size,passive):
    e=r['limit'] if passive else r['entry']
    qty=size/e
    return (qty*(r['side']*(r['exit']-e)+r['funding']),
            qty*((5 if passive else 11)*e+11*r['exit'])/10000)


def portfolios(check=None):
    from contextlib import chdir
    with chdir(ROOT/"guide510"):
        g=lanes(inputs())
    phases={r['start']:r['regime'] for r in wld()['base']}
    for j,names in enumerate([('WLD',),('WLD','BTC')]):
        for i,mode in enumerate(('aktiv','halb','aus','passiv','mix')):
            trades=[]
            miss=[]
            skipped=[]
            for y in (2025,2026):
                sizes,_=scale(g,y-1)
                for k in names:
                    for r in year(g[k],y):
                        counter=k=='WLD' and phases[r['start']]==-r['side']
                        amount=sizes[k]/len(names)
                        passive=k=='WLD' and (mode=='passiv' or (mode=='mix' and counter))
                        if mode=='aus' and counter:
                            skipped.append(pnl(r,'Basis',amount))
                            continue
                        if mode=='halb' and counter:
                            amount/=2
                        if passive and r['limit'] is None:
                            miss.append(pnl(r,'Basis',amount))
                            continue
                        gross,cost=split(r,amount,passive)
                        if check:
                            check(r,amount,passive,gross,cost)
                        trades.append((y,r['end'],gross,cost,passive,amount))
            gross=fsum(t[2] for t in trades)
            cost=fsum(t[3] for t in trades)
            values=[]
            for y in (2025,2026):
                events=defaultdict(float)
                for yr,t,v,c,_,_ in trades:
                    if yr==y:
                        events[t]+=v-c
                peak=equity=dd=0.
                for t in sorted(events):
                    equity+=events[t]
                    peak=max(peak,equity)
                    dd=max(dd,peak-equity)
                values.extend((equity,dd))
            if i==0:
                baseline=cost
            yield [f'PF{131+5*j+i}','+'.join(names),mode,len(trades),sum(t[4] for t in trades),
                   len(miss),fsum(miss),len(skipped),fsum(skipped),fsum(t[5] for t in trades),
                   gross,cost,baseline-cost,gross-cost,gross-2*cost,*values]


if __name__=='__main__':
    print('# Guide560 · Einzelprüfungen')
    table('Trend in R','ID Gruppe Teil N Früh Quote% Netto 2× ex3 Δ',gt())
    table('WLD in USDT','ID BTC Regel N 2024 2025 2026 Netto Δ 2× ex3',lf())
    table('Kosten und Risiko in USDT','ID Gruppe Regel N Maker Verpasst MissPnL Gesperrt SkipPnL Nominal Brutto Kosten Ersparnis Netto 2× 2025 DD25 2026 DD26',portfolios())
    # Descriptive robustness check of LF181 only. No alternative entry path.
    def neutral():
        for y in (2024,2025,2026):
            g=[r for r in wld()['base'] if r['regime']==0 and r['year']==y]
            v=[pnl(r,'Basis',r['size'],stress=2) for r in g]
            yield [y,len(g),len({r['start']//86400 for r in g}),fsum(v),fsum(sorted(v)[:-3])]
    table('Nachträgliche Aufteilung von LF181 in USDT','Jahr N UTC-Einstiegstage 2× 2×ex3',neutral())
