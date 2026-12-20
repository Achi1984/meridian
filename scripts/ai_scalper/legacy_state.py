"""Private, versioned JSON graph for the 20261220 paper observers."""
from collections import Counter,deque
from pathlib import Path
import hashlib,json,os,zlib
from engine import Arena,Bot
from shadow import Shadow
from challenger import Candidate,Challenger
from comparison import Trial
from forward import Forward
from sentinel import Sentinel
from maker_depth import PairedMaker,Depth
from maker_volume import VolumeMaker,VolumeDepth

TYPES={x.__name__:x for x in (Arena,Bot,Shadow,Candidate,Challenger,Trial,Forward,Sentinel,PairedMaker,Depth,VolumeMaker,VolumeDepth)}
START=1797758734

def require(ok):
    if not ok:
        raise ValueError('legacy state mismatch')

def pack(root):
    seen={}
    def enc(x):
        if x is None or type(x) in (str,int,float,bool):
            return x
        if id(x) in seen:
            return ['ref',seen[id(x)]]
        i=len(seen)
        seen[id(x)]=i
        k=type(x).__name__
        if type(x) in (tuple,list,deque):
            v=[enc(a) for a in x]
            if k=='deque':
                v=[x.maxlen,v]
        elif type(x) in (dict,Counter):
            v=[[enc(a),enc(b)] for a,b in x.items()]
        elif isinstance(x,Path):
            k,v='path',None
        else:
            require(TYPES[k] is type(x))
            v={a:enc(b) for a,b in vars(x).items()}
        return [i,k,v]
    data=zlib.compress(json.dumps([1,enc(root)],allow_nan=False,separators=(',',':')).encode(),1)
    return hashlib.sha256(data).digest()+data

def unpack(blob,path):
    require(hashlib.sha256(blob[32:]).digest()==blob[:32])
    version,tree=json.loads(zlib.decompress(blob[32:]))
    require(version==1)
    seen={}
    def dec(x):
        if not isinstance(x,list):
            return x
        if x[0]=='ref':
            return seen[x[1]]
        i,k,v=x
        if k=='path':
            y=Path(path)/'comparison-v1.json'
        elif k in ('tuple','list'):
            y=[dec(a) for a in v]
            if k=='tuple':
                y=tuple(y)
        elif k=='deque':
            y=deque((dec(a) for a in v[1]),maxlen=v[0])
        elif k in ('dict','Counter'):
            y=Counter() if k=='Counter' else {}
            for a,b in v:
                key=dec(a)
                y[key]=dec(b)
        else:
            y=object.__new__(TYPES[k])
            vars(y).update({a:dec(b) for a,b in v.items()})
        seen[i]=y
        return y
    return dec(tree)

def valid(state,t):
    m,s,v,f=state
    require([type(x) for x in state]==[PairedMaker,Sentinel,VolumeMaker,Forward])
    require(all(x.start==START for x in state))
    require(t>=START and m.asof==s.asof==v.asof==f.last==t)
    require(not (f.error or f.candidate_error or s.stopped or m.depth_test.halted or v.depth_test.halted or v.volume.halted))
    require(all(b.windows is f.candidate.arena.history for b in f.candidate.arena.bots))

def persist(folder,state,t):
    valid(state,t)
    blob=pack(state)
    valid(unpack(blob,folder),t)
    tmp=folder/'pending.bin'
    with tmp.open('wb') as out:
        out.write(blob)
        out.flush()
        os.fsync(out.fileno())
    cur=folder/'current.bin'
    if cur.exists():
        try:
            old=unpack(cur.read_bytes(),folder)
            valid(old,old[0].asof)
        except Exception:
            require((folder/'previous.bin').exists())
        else:
            require(old[0].asof<=t)
            cur.replace(folder/'previous.bin')
    tmp.replace(cur)
    fd=os.open(folder,os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
