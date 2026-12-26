"""Independent exit, accounting and input checks, #2617, #2609."""
from experiment import *
def verify(folder,out):
    guard()
    from scripts.m193_reference.reference import exit_at
    from scripts.m19_reference.reference import settle as ref
    books,_=read(folder)
    exits=0
    for s,(b,r,off,flags) in books.items():
        for i in flags:
            if dynamic(b,i-off)!=exit_at(b,i-off): raise ValueError('exit')
            exits+=1
    with (out/'runs.csv').open() as f:
        summary={x['id']:x for x in csv.DictReader(f)}
    seen=defaultdict(list)
    with (out/'journal.csv').open() as f:
        for x in csv.DictReader(f):
            guard()
            row=summary[x['id']]
            s=x['symbol']
            b,r,off,flags=books[s]
            t,u=int(x['entry']),int(x['exit'])
            i,j=(t-STARTS[s])//STEP,(u-STARTS[s])//STEP
            px=b[i]['open']
            if j!=(exit_at(b,i) if int(row['trail']) else i+16): raise ValueError('booked exit')
            events=[(y['time'],y['open'],r[y['time']]) for y in b[i:j+1] if y['time'] in r]
            a=ref(1,float(x['notional'])/px,t,u,px,b[j]['open'],events,int(row['bps']))
            if not all(abs(v-float(x[k]))<1e-8 for v,k in zip(a,('gross','fees','funding','net'))):raise ValueError('net')
            seen[x['id']].append((a[-1],float(x['notional'])*(j-i)/4))
    for key,row in summary.items():
        ts=seen[key]
        if len(ts)!=int(row['n']) or abs(sum(x for x,h in ts)-float(row['net']))>1e-5 or abs(sum(h for x,h in ts)-float(row['notional_hours']))>.001: raise ValueError('aggregate')
    print(exits,'raw signals',len(summary),'runs',sum(map(len,seen.values())),'settlements')
if __name__=='__main__':verify(*map(Path,sys.argv[1:]))
