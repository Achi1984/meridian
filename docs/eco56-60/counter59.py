"""ECO59 independent offline reconstruction. Reads original OKX daily tarballs.
python -B counter59.py DIRECTORY
Over-budget pairs are counterfactual diagnostics only. No resizing or orders.
"""
import json
import sys
import tarfile
from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal as D
from hashlib import file_digest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME = 'ALGO-USDT-SWAP'
FEE = D('0.0007')
ARCHIVES = {
    '2026-12-22': '25501e7ed5dfa882654c91a32d7f2ebc6b487835840b56f50ce7cd038fe9ba88',
    '2026-12-23': '0d1ce6b8973d38d6181a76cf381099d2d79bbb82206c2cdf25a12ce9ef8522d3',
    '2026-12-26': '5f86a57d0b3082297d1e7aedfb49a46bcc29093a158093ab4c0ba2dcdf8cc9a1',
}

def require(ok):
    if not ok:
        raise ValueError('incomplete ECO59 evidence')

def verified(path, digest):
    with path.open('rb') as raw:
        require(file_digest(raw,'sha256').hexdigest() == digest)
    return path

def read(name, digest):
    return json.loads(verified(ROOT/name,digest).read_bytes(),parse_float=D)

def reconstruct(lines):
    bids, asks = {}, {}
    stamp = None
    for raw in lines:
        msg = json.loads(raw)
        require(msg['instId']==NAME)
        if msg['action']=='snapshot':
            bids.clear()
            asks.clear()
        else:
            require(stamp is not None and msg['action']=='update')
        stamp = int(msg['ts'])
        for levels, side in ((asks,'asks'),(bids,'bids')):
            for p,q,_ in msg[side]:
                px,sz = D(p),int(q)
                require(px > 0 and sz >= 0)
                if sz:
                    levels[px] = sz
                else:
                    levels.pop(px,None)
    require(bids and asks and max(bids)<min(asks))
    return stamp, sorted(asks.items()), sorted(bids.items(),reverse=True), (max(bids)+min(asks))/2

def scan(path,requests):
    """Keep the original message sequence since the most recent snapshot.
    A later timestamp closes the complete timestamp group of a chosen book.
    """
    pending=iter(sorted(requests))
    target,before=next(pending)
    first_after=None
    found={}
    prior=0
    history=[]
    with tarfile.open(path,'r|gz') as archive:
        member=archive.next()
        require(member.isfile() and member.name==path.name[:-7]+'.data')
        for line in archive.extractfile(member):
            t=int(line.partition(b'"ts":"')[2][:13])
            require(t>=prior)
            if (before and t>=target) or (first_after is not None and t>first_after):
                book=reconstruct(history)
                require(book[0]<target if before else book[0]==first_after>target)
                found[target]=book
                pair=next(pending,None)
                if pair is None:
                    return found
                target,before=pair
                first_after=None
                require(prior<target)
            if not before and t>target and first_after is None:
                first_after=t
            if b'"action":"snapshot"' in line:
                history=[]
            history.append(line)
            prior=t
    raise ValueError('missing timestamp group')

def size(asks,budget):
    lots=0
    residual=budget
    for px,available in asks:
        cost=10*px*(1+FEE)
        bought=min(available,int(residual//cost))
        residual-=bought*cost
        lots+=bought
        if bought<available:
            require(lots>0 and 0<=residual<cost)
            return lots
    raise ValueError('insufficient depth for sizing')

def value(levels,lots):
    total=D(0)
    for px,available in levels:
        used=min(available,lots)
        total+=10*used*px
        lots-=used
        if not lots:
            return total
    raise ValueError('incomplete execution depth')

def run(folder):
    inputs=read('proof/prev52.json','2b50aed0424c933065c5f67ebe506eb431fccba92ec85a07c309392eaf4556a0')
    rates=read('fund40/ALGO-rates.json','24132855e3cd4ab78160c42b0fd678577a8927dc47fdd0d9d831dfa9a9eb5929')
    marks=read('fund40/marks.json','adb27126f29eb4ca6bdbf862cacce4d9700f31a4c5ecf715d5003f9338859a34')
    settled={int(r['fundingTime']):D(r['realizedRate']) for r in rates if r['instId']==NAME}
    require(len(rates)==len(settled))
    prices={r['t']:D(r['row'][1]) for r in marks if r['symbol']=='ALGO' and r['kind']=='mark'
            and r['row'][-1]=='1' and int(r['row'][0])==r['t']}
    schedules=[]
    jobs=defaultdict(list)
    for event in inputs:
        stamp,raw=event['prev_print'].split(' ALGO_240_PAPER ')
        state=json.loads(raw,parse_float=D)
        require(state['market']==NAME and state['position'] is None and not state['live'])
        dt=datetime.fromisoformat(stamp)
        t=int(dt.timestamp())*1000+dt.microsecond//1000
        start=state['next']
        require(start<t<start+900000)
        schedule=(t,t+1000,start+14400000+1000)
        schedules.append((schedule,min(D(1000),state['cash'])))
        for when in schedule:
            day=datetime.fromtimestamp(when/1000,timezone.utc).date().isoformat()
            jobs[day].append((when,when==t))
    books={}
    for day,requests in jobs.items():
        path=folder/f'{NAME}-L2orderbook-400lv-{day}.tar.gz'
        books.update(scan(verified(path,ARCHIVES[day]),requests))
    require(len(books)==12)
    out=[]
    for n,(schedule,cap) in enumerate(sorted(schedules),1):
        pre,buybook,sellbook=[books[s] for s in schedule]
        lots=size(pre[1],cap)
        buy=value(buybook[1],lots)
        sell=value(sellbook[2],lots)
        entry,exit_=buybook[0],sellbook[0]
        require(pre[0]<entry<exit_)
        daypart=28800000
        funding=sum((10*lots*prices[t]*settled[t] for t in range((entry//daypart+1)*daypart,exit_+1,daypart)),D(0))
        fees=(buy+sell)*FEE
        impact=buy-sell+(sellbook[3]-buybook[3])*lots*10
        require(impact>=0)
        net=sell-buy-fees-funding
        stress=net-fees-impact-max(funding,0)
        out.append(dict(n=n,lots=lots,pre_ts=pre[0],entry_ts=entry,exit_ts=exit_,
                        buy=buy,sell=sell,fees=fees,funding=funding,net=net,
                        stress=stress,stress_debit=buy*(1+2*FEE)+(buy-buybook[3]*lots*10),
                        over=buy*(1+FEE)>cap))
    return out

if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1])),default=str,indent=2))
