"""Weekly target notionals intersected with closed paper intervals only."""
import hashlib
from replay import ROOT,choose,read_panel,pd,D

def overlap(picks,allocation):
    u=pd.read_csv(ROOT/'universe.csv').set_index('symbol')
    rows=[]
    for (date,model),g in picks.groupby(['entry','model']):
        start=int(date.timestamp()*1000)
        end=start+7*D
        if not (len(g)==4 and g.weight.abs().sum()==1 and g.weight.sum()==0):
            raise ValueError('incomplete target')
        exits={s:min(end,int(u.loc[s,'deliveryDate'])) for s in g.symbol}
        left=max(start,int(allocation.start.min()))
        right=min(end,int(allocation.end.max()))
        points=sorted({left,right}|{t for t in [*allocation.start,*allocation.end,*exits.values()] if left<t<right})
        if left>=right:raise ValueError('no overlap')
        for k in ['original','joint']:
            hours=over=peak=0
            for t,v in zip(points,points[1:]):
                s=g[g.symbol.map(exits)>t]
                gross=1000*s.weight.abs().sum()
                book=allocation.loc[(allocation.start<=t)&(t<allocation.end),k].sum()
                peak=max(peak,book+gross)
                duration=(v-t)/3600000
                if book>1e-8 and gross>0:hours+=duration
                if book+gross>1000+1e-8:over+=duration
            rows.append(dict(entry=str(date.date()),model=model,complete=end<=1798502400000,
                             qf=k,overlap_h=hours,above_1000_h=over,peak_usdt=round(peak,6)))
    return pd.DataFrame(rows)

def allocation():
    path=ROOT/'../qf31/allocation.csv'
    if hashlib.sha256(path.read_bytes()).hexdigest()!='fce78a614665696a7bae417e027af1e9779cfdebec635071b6de83bcc18c5ef9':
        raise ValueError('QF31 snapshot')
    return pd.read_csv(path)

if __name__=='__main__':
    data=overlap(choose(*read_panel()),allocation())
    data.to_csv(ROOT/'overlap.csv',index=False)
    print(data.to_string(index=False))
