"""Offline restricted OKX books fixture recorder. No socket, timer or API client."""
from decimal import Decimal as D
from pathlib import Path
import hashlib,json,os,re
DAY=946684800000
SYMBOLS=('ALGO-USDT-SWAP','WLD-USDT-SWAP')
def check(v):
    if not v:raise ValueError('invalid or incomplete offline evidence')

def unique(entries):
    check(len(entries)==len(dict(entries)))
    return dict(entries)

def number(s):
    check(type(s)==str and re.fullmatch(r'[0-9]{1,12}(?:[.][0-9]{1,12})?',s))
    return D(s)

def decode(frames):
    check(type(frames)==list and frames)
    symbol=frames[0]['instrument']
    check(symbol in SYMBOLS)
    prev=-1
    book={'bids':{},'asks':{}}
    states=[]
    ex=rx=DAY
    for f in frames:
        check(set(f)=={'instrument','received','raw'} and f['instrument']==symbol)
        check(type(f['raw'])==str and len(f['raw'])<=200000)
        msg=json.loads(f['raw'],object_pairs_hook=unique)
        check(msg['arg']==dict(channel='books',instId=symbol))
        check(msg['action']==('snapshot' if prev==-1 else 'update'))
        check(type(msg['data'])==list and len(msg['data'])==1)
        row=msg['data'][0]
        check(type(row['ts'])==str and row['ts'].isdigit())
        t=int(row['ts'])
        now=f['received']
        check(type(now)==int and ex<=t<=now<DAY+86400000 and rx<=now)
        cur=row['seqId']
        check(type(cur)==type(row['prevSeqId'])==int and cur>=0 and row['prevSeqId']==prev)
        heartbeat=not row['asks'] and not row['bids']
        check((heartbeat and cur==prev) or (not heartbeat and cur>prev))
        for side,levels in book.items():
            items=row[side]
            check(type(items)==list and len(items)<=400)
            touched=set()
            for item in items:
                check(type(item)==list and len(item)==4)
                p,q=map(number,item[:2])
                check(p>0 and p not in touched and item[2]=='0' and type(item[3])==str and item[3].isdigit())
                touched.add(p)
                if q:levels[p]=q
                else:
                    check(p in levels)
                    del levels[p]
            check(0<len(levels)<=400)
        check(max(book['bids'])<min(book['asks']))
        prev,ex,rx=cur,t,now
        states.append((max(book['bids']),min(book['asks']),sum(book['bids'].values()),sum(book['asks'].values())))
    return states

def encode(obj):
    return json.dumps(obj,sort_keys=True,ensure_ascii=True,separators=(',',':')).encode()+b'\n'

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def record(path,frames):
    states=decode(frames)
    from verify30 import verify
    check(states==verify(frames))
    chain='0'*64
    with Path(path).open('xb') as out:
        for i,f in enumerate(frames):
            line=encode(dict(index=i,previous=chain,frame=f))
            out.write(line)
            chain=digest(line)
        out.flush()
        os.fsync(out.fileno())
    return dict(count=len(frames),head=chain,state='OFFLINE_ONLY')

def restore(path,receipt):
    frames=[]
    chain='0'*64
    with Path(path).open('rb') as src:
        for i,line in enumerate(src):
            rec=json.loads(line,object_pairs_hook=unique)
            check(line==encode(dict(index=i,previous=chain,frame=rec['frame'])))
            chain=digest(line)
            frames.append(rec['frame'])
    check(receipt==dict(count=len(frames),head=chain,state='OFFLINE_ONLY'))
    states=decode(frames)
    from verify30 import verify
    check(states==verify(frames))
    return states

def fixture(symbol):
    frames=[]
    for i,(prev,seq,bids,asks) in enumerate([
        (-1,10,[['99','2','0','1'],['98','1','0','1']],[['101','4','0','1']]),
        (10,15,[['99','0','0','0'],['100','3','0','1']],[]),
        (15,15,[],[]),
        (15,19,[],[['101','2','0','1'],['102','3','0','1']])]):
        t=DAY+1000+i*100
        msg=dict(arg=dict(channel='books',instId=symbol),action='update' if i else 'snapshot',
                 data=[dict(ts=str(t),prevSeqId=prev,seqId=seq,bids=bids,asks=asks,checksum=0)])
        frames.append(dict(instrument=symbol,received=t+10,raw=encode(msg).decode().strip()))
    return frames
