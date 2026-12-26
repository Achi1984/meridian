"""Reconcile each of the 123 paths with M19.29–38 source panels."""
import sys,math,json,hashlib,csv
from pathlib import Path
from download import guard,STEP,END,PARTS
HERE=Path(__file__).parent
def sha(data):
    return hashlib.sha256(data).hexdigest()
def panel(rows,t,n):
    if len(rows)!=n: raise ValueError('n')
    result=[]
    for i,x in enumerate(sorted(rows,key=lambda x:int(x[0]))):
        at=int(x[0])
        guard(at)
        o,h,l,c,v=map(float,x[1:6])
        if (at!=t+i*STEP or at>=END or x[-1]!='1' or not
            (0<l<=min(o,c)<=max(o,c)<=h<math.inf and 0<=v<math.inf)):
            raise ValueError(('invalid',t,i,x))
        result.append(dict(time=at,open=o,high=h,low=l,close=c,volume=v))
    return result
def compare(path,quotes,bars):
    if len(quotes)!=256 or len(path)<len(quotes):raise ValueError('opens')
    for row in path[:256]:
        if row['open']!=quotes[str(row['time'])]:raise ValueError(('open',row['time']))
    for i in range(0,len(path)-14,15):
        block=path[i:i+15]
        a=block[0]['time']
        expected=bars[a]
        block=[x for x in block if x['volume']>0] or block
        agg=dict(time=a,open=block[0]['open'],high=max(x['high'] for x in block),
                 low=min(x['low'] for x in block),close=block[-1]['close'],
                 volume=math.fsum(x['volume'] for x in block))
        for k in agg:
            if not math.isclose(agg[k],expected[k],abs_tol=1e-8,rel_tol=0):
                raise ValueError((a,k,agg[k],expected[k]))
    if len(path)==721 and path[-1]['volume']>0 and path[-1]['open']!=bars[path[-1]['time']]['open']:
        raise ValueError(('last open',path[-1]['time']))
def build(old,root,short=False):
    guard()
    manifest=json.loads((HERE.parents[1]/'m194'/'pins.json').read_text())
    source=(old/'ALGO.json').read_bytes()
    if sha(source)!=manifest['ALGO.json']:raise ValueError('M19.29 panel changed')
    bars={x['time']:x for x in json.loads(source)['bars']}
    checks=[]
    seen={}
    names=sorted(int(Path(x).stem) for x in manifest if x.startswith('one/'))
    if len(names)!=123:raise ValueError('expected 123')
    target=root/('short' if short else 'paths')
    target.mkdir(exist_ok=True,parents=True)
    for t in names:
        guard(t)
        baseline=(old/'one'/f'{t}.json').read_bytes()
        if sha(baseline)!=manifest[f'one/{t}.json']:raise ValueError('old opens')
        rows=[]
        for offset,n in PARTS[:1] if short else PARTS:
            raw=json.loads((root/'chunks'/f'{t}-{offset}.json').read_text())
            rows.extend(panel(raw,t+offset*STEP,n))
        compare(rows,json.loads(baseline),bars)
        for row in rows:
            if row!=seen.setdefault(row["time"],row): raise ValueError("inconsistent overlap")
        data=json.dumps(rows,separators=(',',':'),allow_nan=False).encode()
        tmp=target/f'{t}.tmp'
        tmp.write_bytes(data)
        tmp.replace(target/f'{t}.json')
        checks.append(dict(time=t,rows=len(rows),zero_volume=sum(x['volume']==0 for x in rows),
            zero_5=sum(x['volume']==0 for x in rows[:5]),sha256=sha(data)))
    if not short:
        dest=HERE/'panels.csv'
        if dest.exists():
            with dest.open() as f:
                if [x['sha256'] for x in csv.DictReader(f)]!=[x['sha256'] for x in checks]:
                    raise ValueError('pinned minute panels changed')
        else:
            with dest.open('w') as f:
                writer=csv.DictWriter(f,fieldnames=checks[0],lineterminator='\n')
                writer.writeheader()
                writer.writerows(checks)
    print(len(checks),sum(x['rows'] for x in checks),sum(x['zero_volume'] for x in checks),sum(x['zero_5'] for x in checks))
if __name__=='__main__':build(Path(sys.argv[1]),Path(sys.argv[2]),'--short' in sys.argv)
