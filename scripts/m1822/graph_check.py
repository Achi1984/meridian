"""Supply independently computed edges for Claude #2564, without using stored clusters."""
from prepare import *
from scipy.sparse.csgraph import connected_components
def run():
    guard()
    x=pd.read_pickle('../v44/x').pct_change(fill_method=None)
    d=read('panel.csv',parse_dates=['day']).set_index('day')
    e=read('../v44/events.csv',parse_dates=['day'],usecols=['day','c'])
    out=[]
    for day,g in e.groupby('day'):
        guard()
        if day not in d.index:continue
        row=d.loc[day]
        n=len(g)
        assert n==row.N
        c=x.loc[day-pd.Timedelta(days=30):day-pd.Timedelta(days=1),g.c].corr(min_periods=30).values
        if n>1 and not np.isfinite(c).all():
            edges=None
            assert pd.isna(row.cluster)
        else:
            matrix=c>=.7
            i,j=np.where(np.triu(matrix,k=1))
            edges=list(zip(i.tolist(),j.tolist()))
            _,labels=connected_components(matrix,directed=False)
            largest=np.bincount(labels).max()
            assert largest==round(row.cluster*n)
        out.append((day,n,None if pd.isna(row.B) else row.B,edges,row.group))
    assert len(out)==1465
    print(len(out),'days independently rebuilt')
    return out
if __name__=='__main__':
    import sys
    data=run()
    if '--claude' in sys.argv:
        import edge
        wrong=[d for d,n,b,e,v in data if edge.classify(n,b,e)!=v]
        print('Claude discrepancies',len(wrong))
        assert not wrong
