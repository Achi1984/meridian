"""Frozen operational snapshot. No prices fetched, no trading or strategy selection."""
import csv, json, statistics, math, sys
from pathlib import Path
from datetime import datetime, timezone
from itertools import combinations
import independent as second

HERE=Path(__file__).resolve().parent
PINS={'costs.csv':'ad1387f06d5f410977b5a2da38e2d24b2ee0dc3575b2a6c8339e2e622f7b9cb1',
      'inventory.csv':'5d2652f3302009fbdbb2504f6d9c3c1485fe2f5003ae1b7a0a2acffdbdaeea20',
      'report.json':second.REPORT,'wld.json':second.WLD}
TIMES='957532c818e82b0a893ee421470c2c3472a77ba0c03c772e7217ceb1bb5f1d43'
LIMIT=1798758000000 # 2027-01-01 Vienna, exclusive

def require(test,why):
    if not test: raise ValueError(why)

def same(a,b,tol=1e-7):
    require(math.isfinite(a) and abs(a-float(b))<tol,'unreconciled amount')

def lag(start,seen):
    require(type(start)==type(seen)==int and 0<start<=seen<LIMIT,'invalid event time')
    return (seen-start)/60000

def flows(row,costs):
    key=row['branch']
    if row['reported_cost_usdt'] is None:
        c=costs[key]
        require(row['family']=='single' and int(c[2])==row['closed'] and
                row['open']==int(c[3])==0,'wrong journal')
        g,fee,flow,n=map(float,c[4:])
        same(g-fee+flow,n)
        same(n,row['total_net_usdt'])
        source='Journal'
    else:
        fee=row['reported_cost_usdt']
        flow=row['reported_funding_usdt']*(1 if row['family']=='mr' else -1)
        source='Kontobericht'
    require(math.isfinite(flow) and math.isfinite(fee) and fee>=0,'missing costs')
    return fee,flow,source

def intersection(a,b):
    require(bool(a|b),'empty sample')
    return [len(a&b),len(a|b),len(a&b)/len(a|b)]

def review(root):
    data={name:second.pinned(root/name,d).decode('utf-8-sig') for name,d in PINS.items()}
    w=json.loads(data['report.json'])
    require(w['as_of_ms']<LIMIT and len(w['accounts'])==25,'snapshot')
    costs={r[0]:r for r in list(csv.reader(data['costs.csv'].splitlines()))[1:]}
    inv=list(csv.reader(data['inventory.csv'].splitlines(),delimiter=';'))[1:]
    require(len(inv)==65,'inventory')
    central={}
    for r in w['accounts']:
        b=r['branch']
        require(b not in central and r['observed_ms']<=w['as_of_ms'],'account')
        fee,flow,src=flows(r,costs)
        same(r['initial_usdt']+r['total_net_usdt'],r['equity_usdt'])
        same(float(next(v for v in inv if v[1]==b)[7].replace(',','.')),r['total_net_usdt'],.000006)
        central[b]=dict(fees=fee,funding=flow,source=src,closed=r['closed'],realized=r['realized_net_usdt'],
                        net=r['total_net_usdt'],opened=r['open'])
    clocks={}
    for line in second.pinned(HERE/'times.tsv',TIMES).decode().splitlines():
        run,job,stamp,script=line.split()
        require(run not in clocks and stamp.endswith('Z'),'clock')
        clocks[run]=(int(datetime.fromisoformat(stamp).timestamp()*1000),job)
    groups={}
    used=set()
    for line in second.pinned(HERE/'events.tsv',second.MANIFEST).decode().splitlines():
        b,_,file,digest=line.split()
        run=file.split('-')[0]
        for x in json.loads(second.pinned(root/b/'events'/file,digest,True)):
            if x['action']=='comparison':continue
            t=x['at']
            kind=x['action']
            pair=groups.setdefault(b,{}).setdefault(t,{})
            require(kind in ('entry','exit') and kind not in pair,'pair')
            used.add(run)
            seen,job=clocks[run]
            pair[kind]=(x,seen,run,job)
    require(used==set(clocks),'clock coverage')
    proof=second.algo(root)
    focus={}
    for b,book in groups.items():
        fills=[]
        for t,pair in sorted(book.items()):
            a,start,run,job=pair['entry']
            e,end,exitrun,exitjob=pair['exit']
            gross=a['qty']*(e['price']-a['entry'])
            fees=a['entry_fee']+e['exit_fee']
            flow=-e['funding']
            net=gross-fees+flow
            same(net,e['net'])
            fills.append(dict(t=t,run=run,job=job,lag=lag(t,start),exitlag=lag(e['exit_time'],end),
                              gross=gross,fees=fees,flow=flow,net=net,turnover=a['qty']*(a['entry']+e['price'])))
        focus[b]=summary(fills)
        for key in ('fees','net','gross'):
            same(focus[b][key],proof['books'][b][key])
        same(focus[b]['fees'],central[b]['fees'])
        same(focus[b]['flow'],central[b]['funding'])
    doc=json.loads(data['wld.json'])
    require(doc['observed_ms']<LIMIT,'WLD cutoff')
    fills=[]
    for r in doc['accounts']['baseline']['ledger']:
        gross,fees,slip,flow=r['gross'],r['fees'],r['slippage'],-r['funding_paid']
        same(gross-fees-slip+flow,r['net'])
        fills.append(dict(t=r['entry_ms'],lag=lag(r['entry_ms'],r['signal_observed_ms']),
                          gross=gross,fees=fees,flow=flow,net=r['net'],slip=slip,
                          turnover=100*(1+r['exit_fill']/r['entry_fill'])))
    focus['WLD']=summary(fills)
    check=second.wld(root)
    for k in ('net','gross','fees'):same(focus['WLD'][k],check[k])
    same(focus['WLD']['flow'],-check['funding_paid'])
    same(focus['WLD']['slip'],check['slippage'])
    same(focus['WLD']['median'],check['median_minutes'])
    sets={k:set(v) for k,v in groups.items()}
    overlap=[[a,b,*intersection(sets[a],sets[b])] for a,b in combinations(sorted(groups),2)]
    distinct=len(set.union(*sets.values()))
    require(distinct==proof['unique_times'],'duplicate count')
    return dict(state='LOCKED',central=central,focus=focus,overlap=overlap,distinct=distinct,
                common=proof['common_times'],inventory=inv)

def summary(fills):
    delay=[r['lag'] for r in fills]
    totals={k:math.fsum(r.get(k,0) for r in fills) for k in ('gross','net','fees','flow','slip','turnover')}
    return dict(**totals,median=statistics.median(delay),minimum=min(delay),maximum=max(delay),
                late=sum(x>0 for x in delay),fills=fills,
                headroom_bp=10000*totals['net']/totals['turnover'])

if __name__=='__main__':
    data=review(Path(sys.argv[1]))
    for b,x in data['focus'].items():
        print(b,len(x['fills']),*(round(x[k],5) for k in ('gross','fees','flow','net','median','headroom_bp')))
    print(data['overlap'])
    print('25 balances, 65 inventory rows / LOCKED')
