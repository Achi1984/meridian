from accounting import read,need,D,json,csv,sys
def evaluate():
    a=read('rows170.json')
    b=read('verify170/result.json')['trades']
    need(len(a)==len(b)==21,'coverage')
    for x,y in zip(a,b):
        for k in ('minutes','n','lots','status','entry_ms','exit_ms','sizing_ms'):
            need(x.get(k)==y.get(k),str((x['n'],k)))
        for k in ('paper','buy','sell','net','fees','funding'):
            if x.get(k) is None:need(y.get(k) is None,k)
            else:need(abs(D(x[k])-D(y[k]))<D('.00000001'),k)
    out={}
    for m in (60,120,240,480):
        allrows=[x for x in a if x['minutes']==m]
        rows=[x for x in allrows if x['status']=='paired']
        total=sum(D(x['net']) for x in rows)
        out[m]=dict(count=len(allrows),paired=len(rows),paper=sum(D(x['paper']) for x in rows),
                    model=total,fees=sum(D(x['fees']) for x in rows),funding=sum(D(x['funding']) for x in rows),
                    without_best=total-max(D(x['net']) for x in rows),actual=None)
    return out
if __name__=='__main__':
    d=evaluate()
    if '--csv' in sys.argv:
        rows=read('rows170.json')
        w=csv.DictWriter(sys.stdout,fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    else:print(json.dumps(d,default=str,indent=2))
