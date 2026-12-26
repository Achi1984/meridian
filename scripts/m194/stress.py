"""Price latency, buy-share sensitivity, independent year attribution."""
from algo import *
def split(ts):
    wins=[t['net'] for t in ts if t['net']>0]
    losses=[t['net'] for t in ts if t['net']<=0]
    pnl=[t['net'] for t in ts]
    return dict(n=len(ts),win=len(wins),mean_w=round(sum(wins)/max(1,len(wins)),4),
        mean_l=round(sum(losses)/max(1,len(losses)),4),median=round(median(pnl),4) if pnl else '',
        top3=round(trim(wins,3),4),no3=round(sum(pnl)-trim(wins,3),4),
        mean_bp=round(np.mean([1e4*t['net']/(t['qty']*t['entry_px']) for t in ts]),4) if ts else '')
def quotes(root,b,sig,begin):
    q={}
    for i,side in sig.items():
        t=b[i]['time']
        if side!=1 or t<begin or t+17*STEP>=END:continue
        guard(t)
        p=root/'one'/f'{t}.json'
        d={int(k):x for k,x in json.loads(p.read_text()).items()}
        if sorted(d)!=list(range(t,t+256*60000,60000)) or any(d[t+STEP*j]!=b[i+j]['open'] for j in range(18)):
            raise ValueError(('minute',t))
        q[t]=d
    return q
def run_stress(root,out):
    guard()
    b,r,start=load(root)
    raw=candidates(b)
    sig=select(raw,*pressure(root))
    stats=[];annual=[];quality=[]
    for w in [1,5,15,30,60]:
        sp,pp=pressure(root,w)
        s=select(raw,sp,pp)
        quality.append(dict(minutes=w,available=len(s),unusable_long=sum(1 for i,d in raw.items() if d==1 and b[i]['time']>=start and not np.isfinite(sp[i-1]+pp[i-1]))))
        for cost in (7,14):
            for label,a,z in [('full',start,END),('older',start,CUT),('repeat',CUT,END)]:
                row,ts=simulate(b,r,s,a,z,'long',cost,f'{label}_{w}m_{cost}')
                stats.append(row)
                if cost==7 and label=='full':
                    for year in range(2022,2027):
                        part=[t for t in ts if datetime.fromtimestamp(t['entry']/1000,timezone.utc).year==year]
                        annual.append(dict(minutes=w,year=year,**split(part)))
    save(out/'windows.csv',stats)
    save(out/'attribution.csv',annual)
    save(out/'availability.csv',quality)
    q=quotes(root,b,sig,start)
    print('minute windows checked',len(q))
    rows=[]
    for delay in (0,1,5,15):
        for c in (7,14):
            row,ts=simulate(b,r,sig,start,END,'long',c,f'lag{delay}_{c}',delay,q)
            if any(t['exit']-t['entry']!=16*STEP for t in ts):raise ValueError('hold')
            rows.append(row)
    save(out/'latency.csv',rows)
if __name__=='__main__':run_stress(*map(Path,sys.argv[1:]))
