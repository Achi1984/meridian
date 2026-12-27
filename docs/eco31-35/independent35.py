"""ECO35. Independent best-quote reconstruction from the original OKX tarballs.
Local reads only. An update exactly at the reference is flagged and excluded.
The output contains quotes and contract quantities, never trade fills.
"""
from concurrent.futures import ProcessPoolExecutor
from collections import defaultdict
from datetime import datetime
from decimal import Decimal
import gzip,json,sys,tarfile
from pathlib import Path
from verify35 import rebuild,check,BASE,stamp

def best(lines,symbol,depth=False):
    sides={'bids':{}, 'asks':{}}
    for line in lines:
        msg=json.loads(line)
        check(msg['instId']==symbol)
        for label,book in sides.items():
            for price,size,_ in msg[label]:
                p,n=Decimal(price),Decimal(size)
                check(p>0 and n>=0)
                if n:
                    book[p]=n
                else:
                    book.pop(p,None)
    bids,asks=sides['bids'],sides['asks']
    bid,ask=max(bids),min(asks)
    check(0<bid<ask)
    if depth:
        return sides
    return [float(x) for x in (bid,ask,bids[bid],asks[ask])]+[int(msg['ts'])]

def one(args):
    folder,symbol,day,targets=args
    stem=f'{symbol}-L2orderbook-400lv-{day}'
    out,ties={},[]
    pending=sorted(targets,reverse=True)
    lines=[]
    prev=0
    with gzip.open(folder/(stem+'.tar.gz'),'rb') as raw,tarfile.open(fileobj=raw,mode='r:') as tar:
        member=tar.next()
        check(member.isfile() and Path(member.name).name==stem+'.data')
        stream=tar.extractfile(member)
        while pending:
            line=stream.readline()
            check(line)
            header=line[:100]
            pos=header.index(b'"ts":"')+6
            t=int(header[pos:pos+13])
            check(prev<=t)
            prev=t
            while pending and t>=pending[-1]:
                ref=pending.pop()
                key=f'{symbol}/{ref}'
                check(lines)
                out[key]=best(lines,symbol,isinstance(targets,dict))
                if t==ref:
                    ties.append(key)
            if b'"action":"snapshot"' in header:
                lines=[line]
            else:
                check(b'"action":"update"' in header)
                lines.append(line)
    if isinstance(targets,dict):
        cash={}
        for ref,orders in targets.items():
            sides=out[f'{symbol}/{ref}']
            for _,label,direction,count,unit in sorted(orders):
                book=sides['asks' if direction>0 else 'bids']
                amount=Decimal(0)
                for price in sorted(book,reverse=direction<0):
                    take=min(count,book[price])
                    amount+=take*unit*price
                    book[price]-=take
                    count-=take
                    if not count:
                        break
                check(not count and amount>0)
                cash[label]=float(amount)
        return cash,ties
    return out,ties

def walk(folder):
    """Illustrative USDT turnover, by leg. No inference of actual arrival.
    These independent probes include the unresolved same-bar WLD #6 for
    arithmetic comparison only. Never count that pair as executable.
    """
    refs=rebuild()[0]
    amounts={}
    for line in (BASE/'src/events.tsv').read_text().splitlines():
        branch,_,file,_=line.split()
        if branch!='v12-algo-240':
            continue
        data=json.loads((BASE/'input'/branch/'events'/file).read_bytes(),parse_float=Decimal)
        for rec in data:
            if rec['action']=='entry':
                amounts['ALGO',stamp(rec['at'])]=(1,int(rec['qty']/10),10)
    data=json.loads((BASE/'input/wld.json').read_bytes(),parse_float=Decimal)
    for rec in data['accounts']['baseline']['ledger']:
        amounts['WLD',stamp(rec['entry_ms'])]=(rec['side'],int(100/rec['entry_fill']),1)
    check(len(amounts)==22)
    groups=defaultdict(dict)
    for row in refs:
        asset=row['instrument'].split('-')[0]
        side,count,unit=amounts[asset,row['model_start']]
        ts=datetime.fromisoformat(row['reference_utc'])
        t=int(ts.timestamp())*1000+ts.microsecond//1000
        key=f"{asset}/{row['number']}/{row['leg']}"
        entry=row['leg']=='entry'
        groups[row['instrument'],row['utc_date']].setdefault(t,[]).append(
            (int(entry),key,side if entry else -side,count,unit))
    out={}
    with ProcessPoolExecutor(max_workers=4) as pool:
        for rows,tied in pool.map(one,[(Path(folder),s,d,q) for (s,d),q in groups.items()]):
            check(not tied)
            out.update(rows)
    check(len(out)==44)
    return out

def run(folder):
    groups=defaultdict(set)
    for r in rebuild()[0]:
        ts=datetime.fromisoformat(r['reference_utc'])
        groups[r['instrument'],r['utc_date']].add(int(ts.timestamp())*1000+ts.microsecond//1000)
    out,ties={},[]
    with ProcessPoolExecutor(max_workers=4) as pool:
        for rows,tied in pool.map(one,[(Path(folder),s,d,q) for (s,d),q in groups.items()]):
            out.update(rows)
            ties.extend(tied)
    check(len(out)==40)
    return out,ties

if __name__=='__main__':
    data,ties=run(sys.argv[1])
    print('equal timestamp:',ties,file=sys.stderr)
    print(json.dumps(data,sort_keys=True,separators=(',',':')))
