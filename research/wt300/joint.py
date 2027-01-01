"""Bounds on relative terminal wealth with identical hidden event histories."""
def ratios(rows,left,right):
    state={(-1,-1):([1.]*3,[1.]*3)}
    for row in rows:
        nxt={}
        j=row['j']
        for busy,(lo,hi) in state.items():
            for present in ([True,False] if row['optional'] else [True]):
                ends=[]
                factors=[]
                for b,name in zip(busy,(left,right)):
                    trade=present and b<j
                    ends.append(row[name]['last'] if trade else max(b,j-1))
                    factors.append([1+r for r in row[name]['net']] if trade else [1.]*3)
                f=[a/b for a,b in zip(*factors)]
                key=tuple(ends)
                low,high=nxt.get(key,([float('inf')]*3,[0.]*3))
                nxt[key]=([min(a,b*c) for a,b,c in zip(low,lo,f)],
                          [max(a,b*c) for a,b,c in zip(high,hi,f)])
        state=nxt
    return [[min(a[i] for a,b in state.values()),max(b[i] for a,b in state.values())] for i in range(3)]
