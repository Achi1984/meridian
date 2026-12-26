"""Matched annual ALGO path, independently replayed using Claude #2604."""
from replay import *
OK='4128f5f4d1730e23bffa98c56763257ad1abede4f88f4fc27d7a6ec0a52028af'
BIN='fdb7f746f21e7f0fea9770a8f28098bc38167004f0aaedd0f4f5c9ed68049318'
FIRST=END-365*96*STEP

def load(path,pin):
    if digest(path)!=pin: raise ValueError('checksum')
    d=json.loads(path.read_text())
    d['bars']=[x for x in d['bars'] if x['time']>=FIRST]
    d['rates']={k:v for k,v in d['rates'].items() if int(k)>=FIRST}
    return validate(d,FIRST)

def annual(ok,binance,reference,out):
    guard()
    books={'OKX':load(ok,OK),'Binance':load(binance,BIN)}
    out.mkdir(exist_ok=True,parents=True)
    code=reference.read_text()
    if hashlib.sha256(code.rstrip().encode()+b"\n").hexdigest()!="ec4ab36fd2f948c449ccb84e6bd8b8626552747b855ded494d8f60f4b8697d31": raise ValueError("reference mismatch")
    orig='2 * FEE * factor * notional'
    if code.count(orig)!=1: raise ValueError('unexpected fee convention')
    # Adapt #2604 to exit notional in a local copy only
    ns={}
    exec(compile(code.replace(orig,'FEE * factor * qty * (entry + exit_)'),str(reference),'exec'),ns)
    rows,summary=[],[]
    for venue,(b,r) in books.items():
        for source,(candles,_) in books.items():
            v=[x['volume'] for x in candles]
            mixed=[dict(bar,volume=value) for bar,value in zip(b,v,strict=True)]
            for cost in (7,14):
                own=[]
                res=simulate('ALGO',b,r,v,source,cost,own,venue)
                ref=ns['simulate'](mixed,r,cost//7)
                for a,(t,u,net) in zip(own,ref,strict=True):
                    if (a['entry_ms'],a['exit_ms'])!=(t,u) or abs(a['net']-net)>1e-8: raise ValueError('independent check')
                res['matched']=len(ref)
                res['last60_by_entry']=round(sum(x['net'] for x in own if x['entry_ms']>=START),6)
                res['prior305_by_entry']=round(sum(x['net'] for x in own if x['entry_ms']<START),6)
                summary.append(res)
                rows.extend(own)
    save(out/'annual.csv',summary)
    journal(out/'annual_journal.csv',rows)
if __name__=='__main__': annual(*map(Path,sys.argv[1:]))
