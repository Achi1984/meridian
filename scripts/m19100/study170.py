"""Frozen historical and short-window replication. No parameter search."""
from pathlib import Path
import csv
import hashlib
from statistics import median
import sys
from history import guard,M
from study165 import CASES,terms,replay,summarize,weekly,top5,write
from phase130 import phases,DAY
from transfer120 import END

HERE=Path(__file__).parent
CUT=1792627200000+DAY
YEAR23=1672531200000


def frozen(root):
    guard(END)
    for line in (HERE/'frozen170.sha256').read_text().splitlines():
        sha,name=line.split()
        if hashlib.sha256((HERE/name).read_bytes().rstrip(b"\n")+b"\n").hexdigest()!=sha:
            raise ValueError('rule drift '+name)
    path=root/'m198final/coverage.csv'
    if hashlib.sha256(path.read_bytes()).hexdigest()!='7ecb2a24f55fe8257f820c07f6e0caeca6b136dae53136440ab5c3916bdeab1f':
        raise ValueError('liquidity universe drift')
    return list(csv.DictReader(path.read_text().splitlines()))[:30]


def transfer(root,universe):
    import wide170
    phase=phases(root)
    groups={r['symbol']:[] for r in universe}
    features,prices={},{}
    for r in wide170.panel(root):
        s,t,k,h=r['coin'],r['t'],r['first'],r['hold']
        entry=t+5*M
        end=t+(h+15)*M
        guard(end)
        if not CUT<=t<end<END or (s,entry) in features:
            raise ValueError('transfer grid')
        ret=r['returns']
        groups[s].append((entry,end,ret[h,7],ret[h,14],r['price'],True))
        features[s,entry]=dict(coin=s,entry=entry,phase=phase[entry//DAY*DAY],
            **{name:r[name] for name in ('first','strong','p','fade','half','missing')})
        for bp in (7,14):
            for minutes,f in [(k,1.),(120,.5)]:
                if minutes:
                    prices[s,entry,bp,f]=(t+(minutes+15)*M,ret[minutes,bp])
    for r in universe:
        s=r['symbol']
        groups[s].sort()
        if len(groups[s])!=int(r['signals']):
            raise ValueError('signal mismatch '+s)
        r['missing_checks']=sum(features[s,t]['missing'] for t,*_ in groups[s])
    return groups,features,prices


def evaluate(coin,period,left,features,prices,check=None):
    if not left:
        return []
    out=[]
    for bp in (7,14):
        controls={}
        for rule in CASES:
            rows,changes=terms(left,coin,features,prices,bp,rule,set())
            trades,orders=replay(rows,[],changes,bp,'adaptive',coin)
            if rule in ('base','153'):
                controls[rule]=(trades,orders)
            parent='153' if rule.startswith('153+') else 'base'
            ref,prior=controls[parent]
            omit=top5(weekly(ref))
            s=summarize(trades,omit)
            if check:
                check(trades,s)
            changed=sum([x[0] for x in orders[key]]!=[x[0] for x in prior[key]]
                        for key in orders.keys() & prior.keys())
            out.append(dict(coin=coin,period=period,bp=bp,rule=rule,parent=parent,n=len(orders),
                changed=changed,added=len(orders.keys()-prior.keys()),lost=len(prior.keys()-orders.keys()),
                weeks=s['weeks'],net=s['total'],delta=s['total']-summarize(ref,omit)['total'],
                dd_pct=s['dd_pct'],ex5=s['own'],ex_parent5=s['common']))
    return out


def ranking(scores):
    old={r['rule']:int(r['passed']) for r in csv.DictReader((HERE/'gates165.csv').read_text().splitlines())
         if r['coin']=='ALGO' and r['mode']=='adaptive'}
    old['153']=next(int(r['passed']) for r in csv.DictReader((HERE/'gates155.csv').read_text().splitlines())
                    if r['coin']=='ALGO' and r['mode']=='adaptive' and r['rule']=='153')
    result=[]
    for rule in old:
        rows=[s for s in scores if s['rule']==rule and s['bp']==14]
        history=[s for s in rows if s['period'] in ('2022','2023','2022-23')]
        markets=[s for s in rows if s['period']=='transfer']
        result.append(dict(rule=rule,historical_pass=old[rule],
            early_ex5_positive=sum(s['ex5'] is not None and s['ex5']>0 for s in history),
            improved=sum(s['delta']>1e-8 for s in markets),
            worse=sum(s['delta']< -1e-8 for s in markets),active=len(markets),
            median_delta=median(s['delta'] for s in markets),
            affected=sum(s['changed'] for s in markets),
            positive_net=sum(s['net']>0 for s in markets),
            ex5_available=sum(s['ex5'] is not None for s in markets),
            ex5_positive=sum(s['ex5'] is not None and s['ex5']>0 for s in markets)))
    return sorted(result,key=lambda r:tuple(-r[k] for k in
        ('historical_pass','early_ex5_positive','improved','median_delta')))


def run(root,check=None):
    import early170
    from archives170 import verify
    verify(root)
    universe=frozen(root)
    longs,features,prices=early170.panel(root)
    scores=[]
    for period,a,b in [('2022-23',1640995200000,1704067200000),
                       ('2022',1640995200000,YEAR23),('2023',YEAR23,1704067200000)]:
        scores.extend(evaluate('ALGO',period,[r for r in longs if a<=r[0]<b],features,prices,check))
    write('early170.csv',scores)
    groups,extra,marks=transfer(root,universe)
    for coin,rows in groups.items():
        scores.extend(evaluate(coin,'transfer',rows,extra,marks,check))
    write('universe170.csv',universe)
    write('events170.csv',[{k:r[k] for k in ('coin','entry','phase','first','strong','half','p','fade','missing')}
                         for r in [*features.values(),*extra.values()]])
    write('scores170.csv',scores)
    write('ranking170.csv',ranking(scores))


if __name__=='__main__':
    run(Path(sys.argv[1]))
