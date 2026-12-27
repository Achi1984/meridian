"""Independent content audit, no signal construction. Accept only the fixed private ZIP."""
import io,hashlib,json,sys,zipfile,csv
from datetime import datetime,timezone
from collections import Counter
import numpy as np
import pyarrow.parquet as pq

HASH='38dfe7e84ad26a89ca4585f2bc28629bb194815fd88d1cba71cc16953bf67690'
STOP=1796083200000

def check(ok,label):
    if not ok: raise ValueError(label)

def stamp(t):
    if str(t).isdigit(): return int(t)
    v=datetime.fromisoformat(t)
    return int((v if v.tzinfo else v.replace(tzinfo=timezone.utc)).timestamp()*1000)

def timeline(values,name):
    x=np.array(values,dtype=np.int64)
    check(x.ndim==1 and x.size and 0<x.min() and x.max()<STOP,name)
    check(np.unique(x).size==x.size,name)
    return len(x),int(x.min()),int(x.max())

def verify(path):
    counts=Counter()
    with zipfile.ZipFile(path) as a:
        names=a.namelist()
        check(len(names)==len(set(names)),'duplicates')
        m=a.read('archive_manifest.json')
        check(hashlib.sha256(m).hexdigest()==HASH,'manifest')
        files=json.loads(m)['files']
        expected={'archive_manifest.json'}
        for info in files:
            name=info['source']
            expected.add(name)
            buf=a.read(name)
            check(hashlib.sha256(buf).hexdigest()==info['extract_sha256'],name)
            code=name.split('.')[-1]
            counts[code]+=1
            if code=='zip':
                side=name[:-4]+'.sha256' if '/metrics-' in name else name+'.CHECKSUM'
                expected.add(side)
                check(a.read(side).decode().split()[0]==info['extract_sha256'],name)
                with zipfile.ZipFile(io.BytesIO(buf)) as z:
                    member,=z.namelist()
                    rows=list(csv.reader(io.StringIO(z.read(member).decode())))
                    if not rows[0][0][:1].isdigit(): rows=rows[1:]
                    t=[stamp(v[0]) for v in rows]
                    if 'USDT-15m-' in name or 'USDT-1d-' in name:
                        check(all(int(v[6])<STOP for v in rows),name)
            elif code=='csv':
                t=[stamp(v[0]) for v in list(csv.reader(io.StringIO(buf.decode())))[1:]]
            elif code=='json':
                data=json.loads(buf)
                if isinstance(data,dict):
                    rates=list(map(int,data['rates']))
                    if rates:timeline(rates,name)
                    data=data['bars']
                t=[v['time'] for v in data]
            elif code=='npz':
                with np.load(io.BytesIO(buf),allow_pickle=False) as d:t=d['time']
            elif code=='parquet':
                table=pq.read_table(io.BytesIO(buf),columns=['date','ticker']).to_pandas()
                groups=[timeline(g.date.astype('datetime64[ms]').astype('int64'),name) for _,g in table.groupby('ticker')]
                check(set(table.ticker)=={'SPY','QQQ','GLD'},name)
                actual=(sum(g[0] for g in groups),min(g[1] for g in groups),max(g[2] for g in groups))
            else:raise ValueError(name)
            if code!='parquet':actual=timeline(t,name)
            check(actual==(info['rows'],info['first_ms'],info['last_ms']),name)
        check(set(names)==expected,'file coverage')
        print(dict(counts),len(files),'verified')
if __name__=='__main__':verify(sys.argv[1])
