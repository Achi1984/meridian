"""Private archive v2 only. No acquisition, clock override, model selection or live interface."""
import hashlib
import io
import json
import math
import sys
import tempfile
import zipfile
from pathlib import Path
from contextlib import contextmanager
import archive_check

HERE = Path(__file__).resolve().parent
ZIP = '0560c4c65e16016241fc2c87d78aea6ac1e5cbe657e108669fd4b2b17a975586'
PINS = '69026afc4f9df96377ce427e8c6b2427d242d0a38d15d6d59f856da275a0d3fd'
FIRST, MID, STOP = 1640995200000, 1704067200000, 1796083200000
DAY = 86400000

def require(test, name):
    if not test:
        raise ValueError(name)

def pinned(path, digest):
    require(path.is_file() and not path.is_symlink(),'file')
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest()==digest, 'digest '+path.name)
    return raw

@contextmanager
def archive(path):
    raw = pinned(path, ZIP)
    archive_check.verify(io.BytesIO(raw))
    with tempfile.TemporaryDirectory() as d:
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            z.extractall(d)
        root=Path(d)
        index=json.loads((root/'archive_manifest.json').read_bytes())
        require(index['cutoff_exclusive_ms']==STOP and len(index['files'])==577,'cutoff')
        yield root

def validate(events,early):
    require(type(early) is bool,'window')
    lo,hi=(FIRST,MID) if early else (MID,STOP)
    unique=set()
    for t,s,x,final,part in events:
        require(s in ('ALGO','ADA','DOGE','ETH','SOL','XRP'),'symbol')
        key=(t,s=='ALGO')
        require(key not in unique,'duplicate sleeve')
        unique.add(key)
        require(type(t) is int and lo+28*DAY<=t<hi and math.isfinite(x) and x>0,'entry')
        for u,y,f in ([part,final] if part is not None else [final]):
            require(type(u) is int and t<u<hi,'exit')
            require(math.isfinite(y) and y>0 and math.isfinite(f),'price or funding')
        if s!='ALGO':
            require(t%DAY==900000 and final[0]==t+DAY and part is None,'rotation')
        elif part is not None:
            require(part[0]<final[0],'partial')

def input_events(root, early):
    from algo import algo
    from rotation import rotation
    events=[(int(t),'ALGO',x,last,part) for t,x,last,part in algo(root,early)]
    events.extend((t,s,x,(t+DAY,y,f),None) for t,s,x,y,f in rotation(root,early))
    validate(events,early)
    return sorted(events)

def original_inputs(events,bp):
    require(bp in (7,14),'cost')
    streams={'algo':[],'long':[]}
    changes={}
    def rate(leg,price,b):
        _,y,f=leg
        return (y-price-f-(price+y)*b/10000)/price
    for t,s,x,last,part in events:
        algo=s=='ALGO'
        streams['algo' if algo else 'long'].append(
            (t,last[0],rate(last,x,7),rate(last,x,14),x if algo else s))
        if part is not None:
            changes[t]=(part[0],rate(part,x,bp),.5)
    return streams,changes

def original_ledger(code, events, bp,early):
    """Run only the pinned ledger in isolated Python, keeping the original history.guard."""
    import subprocess
    validate(events,early)
    streams,changes=original_inputs(events,bp)
    with tempfile.TemporaryDirectory() as d:
        for line in pinned(HERE/'source_files.sha256',PINS).decode().splitlines():
            sha,name=line.split()
            (Path(d)/name).write_bytes(pinned(code/name,sha))
        payload=json.dumps([streams,changes,bp],allow_nan=False)
        out=subprocess.run([sys.executable,'-IB','-c',BRIDGE,d],input=payload,
                           capture_output=True,text=True,check=True)
    return json.loads(out.stdout)

BRIDGE="""
import sys,json
from collections import defaultdict
sys.path.insert(0,sys.argv[1])
import study180
streams,changes,bp=json.load(sys.stdin)
# Same dummy features as study195.analyze for limited=False, never used to scale.
features=defaultdict(lambda:dict(b=False,v=False,sigma=defaultdict(float)))
_,journal,n,conflicts=study180.ledger(streams,{int(t):v for t,v in changes.items()},
                                    bp,'algo_long',features,False)
print(json.dumps([journal,n,conflicts],allow_nan=False))
"""
