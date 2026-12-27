"""Private offline audit of M22.51–60. No network or operational writes."""
import csv
import json
import math
from pathlib import Path
import sys

BAR=900000
LOCK=1798758000000
FEE=.0007
# Read-only GitHub branch snapshots. No trading data in source control.
PINS={
    'mr-paper-mr07': '695b7d70a1a83e0f4020752cd133945e816b96bf',
    'mr-paper-mr08': '852fc862a63921d713d7fd0a19020a545807f7ec',
    'mr-paper-mr09': '4aef0f426541a8b6bf445a3d78fba9648a951ad7',
    'mr-paper-mr10': 'c0555162c3f942c7c259e80ba10b1b4336ae57e0',
    'v12-algo-120': 'db4664478a31748ece50781c97e6decb7a87a901',
    'v12-algo-240': 'd28bd09bfd9103baeab1e2be43692480c2a9b163',
    'v12-algo-480': 'd849e8e29167c250a39a380fe1aae8173f092375',
    'v12-algo-paper': '5a18aece7f6fc9c43495b0b85c6ab4ae8b31b7cc',
    'v12-corr-5000': '7d137993f311f21d555086b50690d3e492455f58',
    'v12-ena-240': 'ad2e10e97a2d9c383d7dd13e4af5ffc771feaeb2',
    'v12-ena-480': '73bc84f09ef7dd54b82f97408d3f01e0663637ac',
    'v12-etc-240': 'bbfc78e7eb375ea504ffc5377f31910110ba486d',
    'v12-etc-480': '7942717f31bea940abadbc46565fbd375f057bd7',
    'v12-icp-120': '40988fe8d570e531912ded2d2096173f85c1c7b8',
    'v12-icp-240': 'd8d7e90d8d4632d7aae929700a3c91399199a8c6',
    'v12-icp-480': 'b6b4057a7cb5e46cbac50583924a9b3cdb74a493',
    'v12-icp-paper': '01a2f9c94e80400e1b802ec2ad33691b45133b84',
    'v12-ltc-240': '882801b8ad7d25774278f2ce562229ec40db3155',
    'v12-ltc-480': 'c040e8287d975dfd62d456a05206af168f231d34',
    'v12-maker108': 'a535a0c6ad4d84aa569df05fb037066f8dabaeda',
    'v12-phase-bull': '6c8c864907b222103436a88913ab92b2c3d23abb',
    'v12-phase-switch': '58a6cb8112df40b797b36de6c8ddfe934276f86e',
    'v12-portfolio-5000': '7d05c472017cb0e70ceded06adfd0022f76736cb',
    'v12-young-adaptive': '188b081ca28edef75956034639345f66a540162e',
    'v12-young-fixed': 'c7791a3715e224d90e746844515f7a335f44e34b',
}


def near(a,b):
    if not (math.isfinite(a) and math.isfinite(b) and abs(a-b)<1e-8):
        raise ValueError('inconsistent ledger')


def reconcile(name,s,events):
    _,symbol,tag=name.split('-')
    minutes=60 if tag=='paper' else int(tag)
    start=s['start']
    end=s['observed_until']
    if (s['market']!=symbol.upper()+'-USDT-SWAP' or s.get('minutes',60)!=minutes
            or s['mode']!='paper' or s['live'] is not False or s['position'] is not None
            or s['initial']!=1000 or not 0<start<end<LOCK or s['next']!=end):
        raise ValueError('unexpected state')
    pairs={}
    for e in events:
        t=e['at']
        if type(t)!=int or not start<=t<end or t%BAR:
            raise ValueError('time')
        action=e['action']
        if action=='comparison' and minutes==480:
            if not t<=e['through']<LOCK:
                raise ValueError('comparison time')
            continue
        row=pairs.setdefault(t,{})
        if action not in ('entry','exit') or action in row:
            raise ValueError('invalid action')
        row[action]=e
    if len(pairs)!=s['closed']:
        raise ValueError('coverage')
    cash=stress=1000.
    available=start
    gross=fee=funding=0.
    for t,row in sorted(pairs.items()):
        if len(row)!=2 or t<available:
            raise ValueError('unpaired or overlapping')
        entry,exit=row['entry'],row['exit']
        available=t+minutes*60000
        x,y=entry['entry'],exit['price']
        if exit['exit_time']!=available or available>=end or min(x,y,cash,stress)<=0:
            raise ValueError('exit or price')
        qty=min(1000.,cash)/x
        for e in (entry,exit):
            near(e['entry'],x)
            near(e['qty'],qty)
            near(e['entry_fee'],qty*x*FEE)
        near(entry['funding'],0)
        near(exit['exit_fee'],qty*y*FEE)
        paid=exit['funding']
        move=qty*(y-x)
        cost=qty*(x+y)*FEE
        net=move-cost-paid
        near(exit['gross'],move)
        near(exit['net'],net)
        cash+=net
        stress+=min(1000.,stress)/x*((y-x)-2*FEE*(x+y)-paid/qty)
        gross+=move
        fee+=cost
        funding+=paid
    for v in (s['cash'],s['equity'],s['net']+1000,gross-fee-funding+1000):
        near(cash,v)
    return dict(n=len(pairs),gross=gross,fee=fee,funding=funding,net=cash-1000,
                double=stress-1000),{(symbol,t) for t in pairs}


def audit(root,inventory):
    with inventory.open(encoding='utf-8-sig') as stream:
        groups=[(r['Gruppe'],r['Konto']) for r in csv.DictReader(stream,delimiter=';')
                if r['Gruppe'] in ('01 Paper','02 Vorwärtstest')]
    if len(groups)!=25 or sum(g=='01 Paper' for g,_ in groups)!=20 or {n for _,n in groups}!=set(PINS):
        raise ValueError('inventory')
    results={}
    unique=set()
    counts={}
    for group,name in groups:
        folder=root/name
        if json.loads((folder/'sha.json').read_text())!=PINS[name]:
            raise ValueError('snapshot')
        s=json.loads((folder/'state.json').read_text())
        if name.startswith('mr-paper-'):
            if s['paper'] is not True or not 0<s['start']<=s['last']<LOCK/1000:
                raise ValueError('MR snapshot')
            n=len(s['closed'])
        else:
            if s['live'] is not False or not 0<s['start']<=s['observed_until']<LOCK:
                raise ValueError('snapshot')
            n=s['closed']
        counts[name]=n
        if name.split('-')[1] in ('algo','icp','etc','ena','ltc'):
            events=[e for f in (folder/'events').glob('*.json') for e in json.loads(f.read_text())]
            results[name],keys=reconcile(name,s,events)
            unique.update(keys)
    if len(results)!=14:
        raise ValueError('single accounts')
    return dict(counts=counts,accounts=results,unique=len(unique),
                totals={k:math.fsum(r[k] for r in results.values()) for k in next(iter(results.values()))})


if __name__=='__main__':
    print(json.dumps(audit(*map(Path,sys.argv[1:])),indent=2))
