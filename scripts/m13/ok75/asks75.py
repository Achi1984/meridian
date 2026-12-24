"""Public OKX L2, module 4. Replay archived updates only. No account access."""
import csv, hashlib, json, math, sys, tarfile, tempfile, time, urllib.request, urllib.parse
from datetime import date
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

DAY = 86400000
EPOCH = date(1970,1,1)
CUTOFF = (date(2026,12,1)-EPOCH).days*DAY
FIELDS = 'coin day minute ts_ms bid ask ask_contracts sha256 error'.split()


def jobs(src):
    groups=defaultdict(set)
    for r in csv.DictReader(src):
        if r['venue']!='OKX': continue
        c,d,n=r['coin'],r['day'],int(r['minute'])
        if not (c.isalnum() and c.endswith('USDT') and 1<=n<=7200 and d>='2021-12-01'):
            raise ValueError('scope')
        target=(date.fromisoformat(d)-EPOCH).days*DAY+n*60000
        if target>=CUTOFF: raise ValueError('holdout')
        # A midnight purchase needs the previous UTC archive.
        archive=date.fromordinal(EPOCH.toordinal()+(target-1)//DAY).isoformat()
        groups[c,archive].add((target,c,d,n))
    return [(k,sorted(v)) for k,v in sorted(groups.items())]


def url(coin,day):
    inst=urllib.parse.quote(coin[:-4]+'-USDT-SWAP')
    return ('https://static.okx.com/cdn/okx/match/orderbook/L2/400lv/daily/'
            +day.replace('-','')+'/'+inst+'-L2orderbook-400lv-'+day+'.tar.gz')


def events(blob):
    with tarfile.open(fileobj=blob,mode='r|gz',bufsize=262144) as tf:
        for member in tf:
            if not member.isfile(): continue
            with tf.extractfile(member) as f:
                for line in f:
                    if not line.strip(): continue
                    e=json.loads(line)
                    if 'data' in e:
                        for item in e['data']:
                            yield e['action'],item
                    else: yield e['action'],e


def replay(stream,targets):
    out={}
    asks,bids={},{}
    seen=False
    last=None
    j=0
    def capture(t):
        if not seen or not asks or not bids or last is None: return ('','','','','no_book')
        if not 0<t-last<=300000: return ('','','','','stale')
        a,b=min(asks),max(bids)
        if b>=a: return ('','','','','crossed')
        return (last,b,a,asks[a],'')
    for action,e in stream:
        ts=int(e['ts'])
        if ts>=CUTOFF: raise ValueError('holdout')
        if last is not None and ts<last: raise ValueError('time reversal')
        while j<len(targets) and targets[j]<=ts:
            out[targets[j]]=capture(targets[j])
            j+=1
        if j==len(targets): break
        if action=='snapshot':
            bids.clear()
            asks.clear()
            seen=True
        elif action!='update': raise ValueError('bad action '+str(action)[:20])
        if seen:
            for name,book in [('asks',asks),('bids',bids)]:
                for level in e.get(name,[]):
                    price,qty=float(level[0]),float(level[1])
                    if not (0<price<math.inf and 0<=qty<math.inf): raise ValueError('invalid level')
                    if qty: book[price]=qty
                    else: book.pop(price,None)
        last=ts
    for t in targets[j:]: out[t]=capture(t)
    return out


def collect(job):
    (c,day),batch=job
    digest=''
    try:
        if time.monotonic()>deadline: raise TimeoutError('budget')
        with tempfile.TemporaryFile() as f:
            h=hashlib.sha256()
            with urllib.request.urlopen(url(c,day),timeout=30) as resp:
                while True:
                    block=resp.read(1024*1024)
                    if not block: break
                    if f.tell()>650_000_000: raise ValueError('archive too large')
                    h.update(block)
                    f.write(block)
            digest=h.hexdigest()
            f.seek(0)
            out=replay(events(f),sorted({r[0] for r in batch}))
    except Exception as e:
        msg=repr(e)[:140]
        print(c,day,msg,flush=True)
        out={t:('','','','',msg) for t,*_ in batch}
    return [[coin,d,n,*out[t][:4],digest,out[t][4]] for t,coin,d,n in batch]


if __name__=='__main__':
    i=int(sys.argv[1])
    if not 0<=i<8: raise ValueError('shard')
    deadline=time.monotonic()+250
    with open('jobs.csv') as src: data=jobs(src)
    with ThreadPoolExecutor(2) as pool,open(f'asks{i}.csv','w') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(FIELDS)
        for group in pool.map(collect,data[i::8]):
            writer.writerows(group)
            f.flush()
