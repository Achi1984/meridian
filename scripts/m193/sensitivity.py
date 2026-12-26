"""Post-hoc diagnostics. Fixed 15m latency, paired PnL by entry week."""
from experiment import *
def holm(p):
    p=np.asarray(p)
    idx=np.argsort(p)
    result=np.empty_like(p)
    result[idx]=np.minimum(1,np.maximum.accumulate(p[idx]*np.arange(len(p),0,-1)))
    return result

def analyze(folder,out):
    guard()
    books,_=read(folder)
    with (out/'runs.csv').open() as f:
        controls=[r for r in csv.DictReader(f) if r['coins'] in STARTS]
    daily=defaultdict(lambda:np.zeros(N//D))
    with (out/'journal.csv').open() as f:
        for x in csv.DictReader(f):
            if int(x['id'])<66:daily[x['id']][(int(x['entry'])-FIRST)//(D*STEP)]+=float(x['net'])
    rng=np.random.default_rng(2615)
    results=[]
    for s in STARTS:
        b,r,off,flags=books[s]
        delayed={s:(b,r,off,{i+1:v for i,v in flags.items() if i+1<N})}
        n=(N-off)//D
        starts=rng.integers(0,n,(20000,math.ceil(n/28)))
        control={}
        for row in controls:
            if row['coins']!=s:continue
            rule=row['rule']
            cost=int(row['bps'])
            series=daily[row['id']][off//D:]
            if rule=='base': control[cost]=series
            later,_=simulate(delayed,rule,cost)
            result=dict(id=row['id'],symbol=s,rule=rule,bps=cost,delayed_n=later['n'],delayed_net=later['net'],
                        delayed_no5w=later['no5w'])
            for k,y in [('net',series),('paired',series-control[cost])]:
                result[k]=round(sum(y),6)
                if (rule=='base' and k=='paired') or np.count_nonzero(y)<10:
                    result[k+'_p']=1.
                    continue
                cs=np.r_[0,np.cumsum(np.r_[y,y[:27]])]
                draws=(cs[starts[:,:-1]+28]-cs[starts[:,:-1]]).sum(axis=1)
                draws+=cs[starts[:,-1]+(n-1)%28+1]-cs[starts[:,-1]]
                result[k+'_p']=(1+np.count_nonzero(abs(draws-sum(y))>=abs(sum(y))))/20001
            results.append(result)
    for k in ('net','paired'):
        adj=holm([x[k+'_p'] for x in results])
        for x,p in zip(results,adj):x[k+'_holm']=round(p,6)
    save(out/'sensitivity.csv',results)
if __name__=='__main__':analyze(*map(Path,sys.argv[1:]))
