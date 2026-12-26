"""Recompute every funding flow and fee with #2609, including inverse side checks."""
from annual import *
from math import isclose

def verify(archive,ok,binance,reference,folder):
    guard()
    code=reference.read_text()
    if hashlib.sha256(code.rstrip().encode()+b'\n').hexdigest()!='cadbc701802bc7e29ce776ca0014492b6347d120e0281f149bd75933f51adfe5':
        raise ValueError('reference mismatch')
    ns={}
    exec(compile(code,str(reference),'exec'),ns)
    if digest(archive)!=OKX: raise ValueError('archive')
    books={('ALGO','OKX'):load(ok,OK),('ALGO','Binance'):load(binance,BIN)}
    with zipfile.ZipFile(archive) as z:
        for name in z.namelist():
            if name.endswith(('/results.json','/ALGO.json')): continue
            guard()
            s=Path(name).stem if name!='archive/output/history.json' else 'BTC'
            books[s,'OKX']=validate(json.loads(z.read(name)),START)
    total=0
    for name in ('annual_journal.csv','journal.csv'):
        guard()
        with (folder/name).open() as f:
            for x in csv.DictReader(f):
                b,r=books[x['symbol'],x['venue']]
                t,u=int(x['entry_ms']),int(x['exit_ms'])
                guard(t,u)
                i=(t-b[0]['time'])//STEP
                if b[i]['time']!=t or b[i+16]['time']!=u: raise ValueError('alignment')
                events=[(q['time'],q['open'],r[q['time']]) for q in b[i:i+17] if q['time'] in r]
                args=(float(x['qty']),t,u,b[i]['open'],b[i+16]['open'],events,int(x['bps']))
                for side in (-1,1):
                    ref=ns['settle'](side,*args)
                    own=settle(side,*args) if side<0 else [float(x[k]) for k in ('gross','fees','funding_received','net')]
                    if not all(isclose(y,z,abs_tol=1e-8,rel_tol=0) for y,z in zip(own,ref,strict=True)):
                        raise ValueError((x['run'],t))
                total+=1
    print('matched rows',total)
if __name__=='__main__': verify(*map(Path,sys.argv[1:]))
