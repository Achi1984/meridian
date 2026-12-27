"""ECO56. Reconstruct prior inputs from raw prints and audit original job log bounds."""
from pathlib import Path
from statistics import median
from hashlib import sha256
from datetime import datetime
import json
from zipfile import ZipFile
from decimal import Decimal as D

BASE=Path(__file__).resolve().parents[1]
BAR=900000
DAY=86400000
MARKET='ALGO-USDT-SWAP'

def check(value):
    if not value:
        raise ValueError('inconsistent clock or tape evidence')

def pinned(name,digest):
    raw=(BASE/name).read_bytes()
    check(sha256(raw).hexdigest()==digest)
    return raw

def epoch100ns(line):
    whole,sub=line.split()[0].split('.')
    check(len(sub)==8 and sub[-1]=='Z')
    return int(datetime.fromisoformat(whole+'+00:00').timestamp())*10000000+int(sub[:-1])

def bounds(lines):
    times=[epoch100ns(line) for line in lines]
    check(times==sorted(times) and len(lines)==7 and lines[-2].endswith('##[endgroup]'))
    check('paper.py ALGO' in lines[0] and ' ALGO_240_PAPER ' in lines[-1])
    return times[-2],times[-1]

def aggregate(tape,ts,px,qty):
    check(px>0 and qty>0)
    key=ts-ts%BAR
    row=tape.setdefault(key,[px,px,px,px,D(0)])
    row[1]=max(px,row[1])
    row[2]=min(px,row[2])
    row[3]=px
    row[4]+=qty

def build():
    pins={f:h for h,f in map(str.split,pinned('tape40.sha256','ed8f7a0432ea1e03b5633eabfb92d521ea92cab9938453155321aefae8db2100').decode().splitlines())}
    tape={}
    last=None
    for day in range(21,27):
        label=f'2026-12-{day}'
        left=int(datetime.fromisoformat(label+'T00:00:00+08:00').timestamp())*1000
        name=f'{MARKET}-trades-{label}'
        fn=name+'.zip'
        pinned('tape40/'+fn,pins[fn])
        with ZipFile(BASE/'tape40'/fn) as z,z.open(name+'.csv') as stream:
            check(next(stream).strip()==b'instrument_name,trade_id,side,price,size,created_time,source')
            for line in stream:
                symbol,idx,_,price,size,stamp,_=line.split(b',')
                ts,seq=int(stamp),int(idx)
                check(symbol.decode()==MARKET and left<=ts<left+DAY)
                check(last is None or (ts>=last[0] and seq==last[1]+1))
                aggregate(tape,ts,D(price.decode()),D(size.decode()))
                last=ts,seq
    return tape

def signal(seq):
    check(len(seq)==97)
    o,h,_,c,v=seq[-1]
    typical=median([r[4] for r in seq[:-1]])
    return h>=D('1.02')*seq[-4][0] and c<o and c<=D('.995')*h and v>=D('1.5')*typical

def normalize(p,tick):
    fixed=p.quantize(tick)
    check(abs(p-fixed)<=D("1e-15") and fixed%tick==0)
    return fixed

def run():
    spec=json.loads(pinned('l235/ALGO-spec.json','5e2a7a0bf1ec9132c5c6380146a71d690ad51e6b70cfd007af207aca45e5d377'))['data'][0]
    check(spec['instId']==MARKET)
    tick=D(spec['tickSz'])
    prev=json.loads(pinned('proof/prev52.json','2b50aed0424c933065c5f67ebe506eb431fccba92ec85a07c309392eaf4556a0'))
    clips=json.loads(pinned('proof/jobs56.json','29368853630bad7f5ef0c53ed711ea29650d048d6b7da028852e69e980ea46c1'))
    sources=json.loads(pinned('proof/extra52.json','523ded572c3c7d4888daf37e003b94658fddf9b0ee43a64485a9ba90487762b2'))['data']
    sources+=json.loads(pinned('fund40/ALGO-rates.json','24132855e3cd4ab78160c42b0fd678577a8927dc47fdd0d9d831dfa9a9eb5929'))
    rates={}
    for event in sources:
        t=int(event['fundingTime'])
        rate=float(event['realizedRate'])
        check(event['instId']==MARKET and rates.setdefault(t,rate)==rate)
    tape=build()
    out=[]
    for n,(p,j) in enumerate(zip(prev,clips,strict=True),1):
        lines=j['lines']
        check(j['job']==p['js'][0][0] and lines[0]==p['cmd'] and lines[-1]==p['prev_print'])
        shell,printed=bounds(lines)
        state=json.loads(lines[-1].split(' ALGO_240_PAPER ')[1])
        check(state==json.loads(p['state']) and state['position'] is None and not state['live'])
        t=state['next']
        check(state['observed_until']==t and t%BAR==0)
        keys=range(t-97*BAR,t,BAR)
        rows=[[normalize(p,tick) for p in tape[k][:4]]+[tape[k][4]] for k in keys]
        check(signal(rows))
        bars=[dict(time=k,**dict(zip(('open','high','low','close','volume'),map(float,row)))) for k,row in zip(keys,rows)]
        used={k:rates[k] for k in keys if k%(8*3600000)==0}
        digest=sha256(json.dumps([bars,used],sort_keys=True,allow_nan=False).encode()).hexdigest()
        check(digest==state['tail'])
        out.append(dict(n=n,job=j['job'],start=t,raw_bars=len(bars),tail=digest,signal=True,
                        normalized_bars=[k for k,row in zip(keys,rows) if tape[k]!=row],
                        printed_utc=lines[-1].split()[0],T=printed//10000,
                        shell_end_to_print_ms=str(D(printed-shell)/10000),receipt=None,order=None))
    check(len(out)==4)
    return out

if __name__=='__main__':print(json.dumps(run(),indent=2))
