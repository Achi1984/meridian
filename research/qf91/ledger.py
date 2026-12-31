"""Public paper journals. ALGO knowledge is a Git commit proxy, never a fill."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import json
import math
import os
import re
import subprocess
import time

REPO='Achi1984/meridian'
STEP=1_800_000


def check(ok):
    if not ok:
        raise ValueError('inconsistent paper journal')


def number(v):
    check(type(v) in (float,int) and math.isfinite(v))
    return v


def equal(v,w):
    check(math.isclose(number(v),number(w),abs_tol=1e-8,rel_tol=1e-10))


def stamp(v,grid=1):
    check(type(v) is int and v>0 and v%grid==0)
    return v


def fetch(url):
    return json.loads(subprocess.check_output(
        ['curl','-fsS','--max-time','35','--retry','2',url],
        env={k:v for k,v in os.environ.items() if k not in ('GH_TOKEN','GITHUB_TOKEN')}))


def api(path):
    if os.environ.get('GH_TOKEN'):
        return json.loads(subprocess.check_output(['gh','api','repos/'+REPO+'/'+path]))
    return fetch('https://api.github.com/repos/'+REPO+'/'+path)


def pin(branch):
    sha=api('branches/'+branch)['commit']['sha']
    check(re.fullmatch('[a-f0-9]{40}',sha))
    return sha


def raw(sha,path):
    if os.environ.get('GH_TOKEN'):
        return json.loads(subprocess.check_output([
            'gh','api','-H','Accept: application/vnd.github.raw+json',
            'repos/'+REPO+'/contents/'+path+'?ref='+sha]))
    return fetch('https://raw.githubusercontent.com/'+REPO+'/'+sha+'/'+path)


def source(minutes):
    sha=pin('v12-algo-'+str(minutes))
    state=raw(sha,'state.json')
    tree=api('git/trees/'+sha+'?recursive=1')
    check(not tree['truncated'])
    paths={}
    for item in tree['tree']:
        path=item['path']
        if path.startswith('events/') and path.endswith('.json'):
            match=re.fullmatch(r'events/([0-9]+)-[0-9]+\.json',path)
            check(match and match[1] not in paths)
            paths[match[1]]=path
    batches=[]
    page=1
    while paths:
        commits=api('commits?sha='+sha+'&path=events&per_page=100&page='+str(page))
        check(commits)
        for c in commits:
            meta=c['commit']
            m=re.fullmatch('ALGO '+str(minutes)+r'm paper checkpoint ([0-9]+)',meta['message'])
            check(m and m[1] in paths)
            date=datetime.fromisoformat(meta['committer']['date'].replace('Z','+00:00'))
            # Public Git timestamps resolve to one second. Use its upper edge.
            batches.append((int(date.timestamp())*1000+999,paths.pop(m[1])))
        page+=1
    with ThreadPoolExecutor(5) as pool:
        events=list(pool.map(lambda p:raw(sha,p[1]),reversed(batches)))
    return state,[(known,path,items) for (known,path),items in zip(reversed(batches),events)],sha


def algo(minutes,state,batches,sha):
    arm='ALGO-'+str(minutes)
    version,admission={120:('V12.61',1797843600000),240:('V12.67',1797845400000)}[minutes]
    boundary=stamp(state['next'],STEP//2)
    check(admission<=boundary<=time.time_ns()//1_000_000 and state['observed_until']==boundary and state['market']=='ALGO-USDT-SWAP'
          and state['minutes']==minutes and state['version']==version and state['live'] is False
          and state['mode']=='paper' and state['initial']==1000 and state['start']==admission)
    trades=[]
    held=None
    last=admission
    last_known=0
    cash=1000.
    for known,path,items in batches:
        check(stamp(known)>=last_known and items)
        last_known=known
        for e in items:
            start=stamp(e['at'],STEP//2)
            price,qty=number(e['entry']),number(e['qty'])
            check(price>0 and qty>0)
            equal(e['entry_fee'],price*qty*.0007)
            if e['action']=='entry':
                check(not held and last<=start<boundary and known>=start+STEP//2)
                equal(qty*price,min(cash,1000))
                equal(e['funding'],0)
                held=dict(arm=arm,start=start,side=1,entry=price,qty=qty,entry_known=known,
                          clock='git_commit_second_upper',revision=sha,entry_source=path)
            else:
                check(e['action']=='exit' and held and held['start']==start)
                equal(held['entry'],price)
                equal(held['qty'],qty)
                end=stamp(e['exit_time'],STEP//2)
                check(end==start+minutes*60_000 and end<boundary and known>=end+STEP//2)
                x=number(e['price'])
                check(x>0)
                equal(e['gross'],qty*(x-price))
                equal(e['exit_fee'],qty*x*.0007)
                fees=e['entry_fee']+e['exit_fee']
                equal(e['net'],e['gross']-fees-number(e['funding']))
                trades.append(dict(**held,end=end,exit_bar_ms=end,exit=x,gross=e['gross'],fees=fees,
                                   slippage=0.,funding=e['funding'],net=e['net'],known=known,
                                   exit_known=known,exit_source=path,reason='time'))
                cash+=e['net']
                last=end
                held=None
    check(type(state['closed']) is int and len(trades)==state['closed'])
    equal(state['net'],cash-1000.)
    p=state['position']
    check((p is None)==(held is None))
    mark_value=0.
    if held:
        check(held['start']==p['at'] and boundary<=p['at']+minutes*60_000)
        equal(held['entry'],p['entry'])
        equal(held['qty'],p['qty'])
        equal(p['entry_fee'],p['entry']*p['qty']*.0007)
        cash-=p['entry_fee']+number(p['funding'])
        mark_value=p['qty']*(number(state['mark'])*(1-.0007)-p['entry'])
    equal(state['cash'],cash)
    equal(state['equity'],cash+mark_value)
    return trades,held


def wld(state,sha):
    check(state['schema']==1 and state['mode']=='forward_paper' and state['orders_placed'] is False
          and state['instrument']=='WLD-USDT-SWAP')
    rules=state['rules']
    for k,v in dict(prior_bars=48,bar_minutes=30,initial_usdt=1000,stake_usdt=100,
                    fee_per_side=.0008,impact_per_side=.0005,stop_pct=2,target_pct=6,max_hold_hours=24).items():
        check(rules[k]==v)
    observed=stamp(state['observed_ms'])
    boundary=stamp(state['next_ms'],STEP)
    check(boundary<=observed<=time.time_ns()//1_000_000)
    a=state['accounts']['baseline']
    trades=[]
    last=stamp(state['start_ms'],STEP)
    known=0
    def entry(p,start,price,source):
        side=p['side']
        check(type(side) is int and side in (-1,1) and number(price)>0)
        receipt=stamp(p['entry_receipt_ms'])
        if trades:
            prev=trades[-1]
            check(start>prev['start'] and (start!=prev['exit_bar_ms'] or side!=prev['side']))
        check(last<=stamp(start,STEP)<boundary and p['signal_ms']==start and p['gate'] is True
              and start<=stamp(p['signal_observed_ms'])<=receipt<=observed
              and receipt>=max(known,start+STEP))
        return dict(arm='WLD',start=start,entry=price,qty=100/price,side=side,entry_known=receipt,
                    clock='paper_receipt',revision=sha,entry_source=source)
    for i,r in enumerate(a['ledger']):
        source='accounts.baseline.ledger['+str(i)+']'
        start=r['entry_ms']
        h=entry(r,start,r['entry_fill'],source)
        side=h['side']
        qty=h['qty']
        end=stamp(r['exit_bar_ms'],STEP)+STEP
        known=stamp(r['exit_receipt_ms'])
        check(start<end<=min(start+49*STEP,boundary) and max(h['entry_known'],end)<=known<=observed)
        x=number(r['exit_fill'])
        check(x>0 and r['reason'] in ('time','gap_stop','opposing_breakout','target','stop'))
        gross=side*qty*(x/(1-side*.0005)-h['entry']/(1+side*.0005))
        after_impact=side*qty*(x-h['entry'])
        equal(r['gross'],gross)
        equal(r['slippage'],gross-after_impact)
        equal(r['fees'],qty*(x+h['entry'])*.0008)
        equal(r['net'],after_impact-r['fees']-number(r['funding_paid']))
        trades.append(dict(**h,end=end,exit_bar_ms=end-STEP,exit=x,gross=r['gross'],fees=r['fees'],
                           slippage=r['slippage'],funding=r['funding_paid'],net=r['net'],known=known,
                           exit_known=known,exit_source=source,reason=r['reason']))
        # An opposing breakout may reverse the prior leg at the same bar open.
        last=end-STEP if r['reason'] in ('opposing_breakout','gap_stop','time','target') else end
    check(type(a['trades']) is int and len(trades)==a['trades'])
    for k in ('net','funding_paid','fees','slippage'):
        equal(a[k],math.fsum(t[k] for t in a['ledger']))
    p=a['position']
    held=None
    if p is not None:
        held=entry(p,p['entryAt'],p['entryFill'],'accounts.baseline.position')
        equal(p['quantity'],held['qty'])
        equal(p['entryFill'],number(p['entryMid'])*(1+p['side']*.0005))
        equal(p['stop'],p['entryFill']*(1-p['side']*.02))
        equal(p['target'],p['entryFill']*(1+p['side']*.06))
        check(boundary<=p['entryAt']+48*STEP)
    equal(a['total_funding_paid'],a['funding_paid']+(number(p['funding_paid']) if p else 0))
    return trades,held


def snapshot():
    def read(arm):
        if arm=='WLD':
            sha=pin('paper-dashboard-data')
            return (*wld(raw(sha,'wld-breakout-forward.json'),sha),sha)
        data=source(arm)
        return (*algo(arm,*data),data[-1])
    with ThreadPoolExecutor(3) as pool:
        results=list(pool.map(read,[120,240,'WLD']))
    trades=[r for rows,_,_ in results for r in rows]
    opens={h['arm']:h for _,h,_ in results if h}
    check(all(r['entry_known']<=time.time_ns()//1_000_000 for r in opens.values()))
    check(all(r['known']<=time.time_ns()//1_000_000 for r in trades))
    pins={arm:r[2] for arm,r in zip(('ALGO-120','ALGO-240','WLD'),results)}
    return sorted(trades,key=lambda r:(r['start'],r['arm'])),opens,pins


def load_full():
    return snapshot()[:2]


def load():
    return load_full()[0]
