"""Offline diagnostic only, pinned to the December snapshot."""
import sys, json, hashlib, csv, io
from contextlib import redirect_stdout
from pathlib import Path
from math import fsum
from datetime import datetime
from collections import defaultdict, Counter

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'ledger-check-20261227'))
from reconcile import run
from snapshot import same, require, blob, number, LIMIT

BAR = 900000


def unique(d, key, value):
    require(key not in d, 'duplicate event')
    d[key] = value


def basket(events):
    purchases = {}
    totals = []
    for e in events:
        if e['action']=='entry':
            unique(purchases,(e['coin'],e['at']),e)
    for e in events:
        if e['action']!='exit':
            require(e['action'] in ('entry','blocked','comparison'), 'basket event')
            continue
        a = purchases.pop((e['coin'],e['at']))
        require(e['at']<e['exit_time'] and min(a['qty'],a['entry'],e['price'])>0,'basket')
        same(a['entry'], e['entry'], 'entry')
        same(a['amount'], e['amount'], 'amount')
        same(a['qty']*a['entry'], a['amount'], 'size')
        same(a['entry_fee'],a['amount']*.0007,'entry fee')
        gross = a['qty']*(e['price']-a['entry'])
        fee = .0007*a['qty']*(a['entry']+e['price'])
        same(fee,e['cost'],'basket fee')
        same(gross-fee-e['funding'],e['net'],'basket net')
        totals.append((gross,fee,-number(e['funding'])))
    require(not purchases,'missing exit')
    return totals


def maker(events,state):
    posts, fills, payments, settled = {},{}, {},set()
    exits = []
    for e in events:
        action = e['action']
        if action=='post':
            unique(posts,(e['coin'],e['signal']),e)
        elif action=='funding':
            unique(payments,(e['coin'],e['at']),e)
        elif action=='exit':
            exits.append(e)
        else:
            require(action in ('expired','fill','blocked','missed'),'maker event')
    same(len(posts),state['orders'],'orders')
    partial = 0
    for e in events:
        if e['action'] not in ('expired','fill'):
            continue
        o = e['order']
        post = posts.pop((e['coin'],o['signal']))
        require(post==dict(o,action='post'),'order changed')
        if e['action']=='expired':
            continue
        q = number(e['qty'])
        require(o['at']+1000<=e['at']<o['signal']+BAR and q>0 and o['lot']>0,'fill time')
        lots = round(q/o['lot'])
        same(lots*o['lot'],q,'lot')
        require(0<lots<=o['lots'] and e['partial'] is (lots<o['lots']),'overfill')
        partial += e['partial']
        same(q*o['limit'],e['amount'],'fill amount')
        same(e['fee'],e['amount']*.0002,'maker fee')
        unique(fills,(e['coin'],e['at']),e)
    require(not posts and partial==state['partials'] and len(fills)==state['fills']
            and len(fills)+state['expired']==state['orders'],'incomplete lifecycle')
    totals = []
    for e in exits:
        p = e['position']
        f = fills.pop((e['coin'],p['at']))
        same(p['qty'],f['qty'],'exit quantity')
        same(p['entry'],f['order']['limit'],'fill price')
        same(p['amount'],f['amount'],'exit basis')
        require(e['at']>p['at'] and p['signal']==f['order']['signal'],'exit time')
        paid = []
        for key,pay in payments.items():
            coin,t = key
            if coin==e['coin'] and p['at']<t<=e['at']:
                require(key not in settled,'repeated funding')
                settled.add(key)
                paid.append(p['qty']*pay['price']*pay['rate'])
                same(paid[-1],pay['paid'],'payment')
        same(fsum(paid),p['funding'],'funding coverage')
        gross = p['qty']*(p['mark']-p['entry'])
        fee = f['fee']+.0007*p['qty']*p['mark']
        same(fee,e['cost'],'fees')
        same(gross-fee-fsum(paid),e['net'],'maker net')
        totals.append((gross,fee,-fsum(paid)))
    require(not fills and settled==payments.keys(),'unpaired events')
    return totals


def mr(x):
    require(not x['closed'],'snapshot changed')
    totals=[]
    for p in x['positions'].values():
        require(p['side'] in (-1,1) and p['qty']>0 and p['at']<=p['updated']<=x['last'],'mark')
        gross=p['side']*p['qty']*(p['mark']-p['entry'])
        fee=.0008*p['qty']*(p['entry']+p['mark'])
        same(gross,p['gross'],'MR gross')
        same(fee,p['cost'],'MR cost')
        same(gross-fee+p['funding'],p['net'],'MR net')
        totals.append((gross,fee,p['funding']))
    return totals


def clock(t):
    return int(datetime.fromisoformat(t).timestamp()*1000)


def timing(folder):
    slots=defaultdict(set)
    counts=Counter()
    for line in (HERE/'jobs.tsv').read_text().splitlines():
        run_id,b,job,status,start,launch,done=line.split()
        require(status=='success' and clock(start)<=clock(launch)<=clock(done)<LIMIT,'job')
        path=folder/('v12-young-'+b)/'events'/(run_id+'-1.json')
        if not path.exists():
            continue
        for e in json.loads(path.read_text()):
            if e['action']!='missed':
                continue
            counts[b]+=1
            require((clock(launch)-30000)//BAR*BAR==e['until'],'unexpected interval')
            for i in range(1,e['windows']+1):
                t=e['until']-i*BAR
                require(t not in slots[b],'duplicate window')
                slots[b].add(t)
    require(counts=={'fixed':31,'adaptive':31} and all(len(v)==32 for v in slots.values()),'timing')
    return slots


def report(snap,folder):
    with redirect_stdout(io.StringIO()):
        stamp,rows,_=run(snap,folder)
    journals=defaultdict(list)
    for line in (HERE/'events.tsv').read_text().splitlines():
        b,h,file,digest=line.split()
        raw=(folder/b/'events'/file).read_bytes().rstrip()
        require(hashlib.sha256(raw).hexdigest()==digest,file)
        journals[b].extend(json.loads(raw))
    result=[]
    for r in rows:
        if r['role']=='legacy':
            continue
        b,k=r['branch'],r['family']
        sha=r['source_blob_sha']
        x=blob(snap/'blobs'/sha,sha)
        fee=number(r['reported_cost_usdt'])
        flow=number(r['reported_funding_usdt'])*(1 if k in ('single','mr') else -1)
        net=r['total_net_usdt']
        require(fee>=0 and r['health']=='fresh' and not r['pending'],'status')
        if k=='maker':
            totals=maker(journals[b],x)
        elif k=='basket':
            totals=basket(journals[b])
        elif k=='mr':
            totals=mr(x)
        elif k in ('young','phase'):
            totals=[]
        else:
            require(k=='single','unknown convention')
            totals=None  # Already independently matched by reconcile.ledger
        gross=net+fee-flow
        if totals is not None:
            same(len(totals),r['closed']+r['open'],'trade count')
            for i,v in enumerate((gross,fee,flow)):
                same(fsum(t[i] for t in totals),v,b)
        result.append((b,r['role'],r['closed'],r['open'],gross,fee,flow,net))
    return result,timing(folder)


if __name__=='__main__':
    data,slots=report(Path(sys.argv[1]),Path(sys.argv[2]))
    buf=io.StringIO()
    w=csv.writer(buf,lineterminator='\n')
    w.writerow(['branch','role','closed','open','gross_USDT','fees_USDT','funding_cashflow_USDT','net_USDT'])
    for row in data:
        w.writerow([*row[:4],*(f'{v:.8f}' for v in row[4:])])
    print(buf.getvalue(),end='')
    print('WARN Young shared intervals',len(slots['fixed']&slots['adaptive']),file=sys.stderr)
