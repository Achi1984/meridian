"""After-the-fact attribution of the paired limit comparison. No rule changes."""
from study120 import events_for, evaluate, trade, summary, emit
from archive import get,index,stamp,COUNT
from replay import settle
import math,json


def verify():
    data,rates,gaps,oi,events=get()
    start=index(stamp(2022,1))
    records=[]
    checked=0
    for s in ('SOL','ALGO'):
        pool=[a for a in events_for(s,data,rates,gaps,oi,events,start,COUNT,[]) if 'primary' in a[3]]
        free=start
        for j,_,d,_ in pool:
            result={}
            for name in ['active','follow','limit']:
                side=-d if name=='follow' else d
                last,status,r,stress=trade(data[s],rates[s],gaps[s],j,COUNT,side,name=='limit')
                result[name]=(last,status,r,stress)
                if name!='limit' and status!='missing':
                    i,ref=settle(data,rates,gaps,(j,0,s,0,side,0,0),COUNT,'plain')
                    assert i==last and ref and abs(ref[1]-r)<1e-12 and abs(ref[2]-stress)<1e-12
                    checked+=1
            if j<free:
                continue
            active,limit=result['active'],result['limit']
            free=max(active[0],limit[0])+1
            if 'missing' in (active[1],limit[1]):
                continue
            records.append([s,j,d,active[0],active[1],active[2],limit[0],limit[1],limit[2]])
        paired=evaluate(pool,data,rates,gaps,start,COUNT,['active','limit'])
        group=[r for r in records if r[0]==s]
        for col,name in [(5,'active'),(8,'limit')]:
            values=[t[col] for t in group if t[col] is not None]
            assert len(values)==paired[name][4]
            assert abs(150*math.prod(1+x for x in values)-paired[name][6])<.000051
        print('CHECK120',s,paired)
    print('CHECK120 active legs vs WT60',checked)
    emit('pairs.json',json.dumps(records,separators=(',',':')))


if __name__=='__main__':
    verify()
