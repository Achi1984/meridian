"""Frozen WT180 follow, SOL only. No replacement of missing time by zeros."""
from collections import Counter,defaultdict
import json
from sources import START,H,Path
from run import BAR,DAY,cascade,flags,select,trade
from collector import clock,complete,spans,merged
from report import summary

def from_recorder(db,start,end):
    if start%BAR or end%BAR or not complete(start,end,list(merged(spans(db)))):
        raise ValueError('incomplete recording')
    return [(t,rx,d) for t,rx,d in db.execute(
        'select t,rx,d from events where rx>=? and rx<? order by rx',(start,end))]

def signals(rows,origin):
    out=defaultdict(set)
    for t,rx,d in rows:
        point=clock(t,rx)
        if point:
            b,s=point
            out[(b-origin)//BAR].add((s,d))
    return out

def replay(groups,data,origin,busy_until=0):
    bars,btc=data['bars'],data['btc']
    rates,oi=({int(k):v for k,v in data[name].items()} for name in ('rates','oi'))
    gaps=set(data['gaps'])
    counts=Counter()
    opportunities=[]
    for k,events in sorted(groups.items()):
        d=cascade(events)
        if not d:continue
        counts['burst']+=1
        j=k+2
        if k<95 or j>=min(len(bars),len(btc)) or not oi.get(k) or not oi.get(k+1):
            raise ValueError(('context',k))
        if not all(b and b[4]>0 for b in (bars[k],bars[k+1],btc[j-97],btc[j-1])):
            raise ValueError(('missing input',k))
        if not all(flags(d,*bars[k][4:6],*bars[k+1][4:6],oi[k],oi[k+1])):continue
        counts['primary']+=1
        if btc[j-1][3]<=btc[j-97][3]:continue
        counts['confirmed']+=1
        if origin+j*BAR<=busy_until or (opportunities and opportunities[-1]['exit']>=origin+j*BAR):continue
        if bars[j] is None:raise ValueError('no entry')
        limit=next((x for x in range(j,len(bars)) if bars[x] is None),len(bars))
        last,status,r,z=trade(bars,rates,gaps,j,limit,d)
        if status in ('missing','end'):raise ValueError(('incomplete exit',j))
        opportunities.append(dict(t=origin+j*BAR,exit=origin+last*BAR,d=d,status=status,r=r,z=z))
    return dict(counts),opportunities

def main():
    data=json.loads(Path('inputs.json').read_text())
    files=json.loads(Path('hours.json').read_text())
    origin=START-DAY
    truth=Counter(map(tuple,data['events']))
    if not truth:raise ValueError('no overlap reference')
    _,prior=replay(signals([(s*1000,s*1000,d) for s,d in data['events']],origin),data,origin)
    expected=list(select([r for r in json.loads(Path('../wt180/extra.json').read_text())[1] if r['t']>=START]))
    assert len(prior)==len(expected)==2
    for a,b in zip(prior,expected):
        assert all(a[k]==b[k] for k in a)
    results={'prior_exit':prior[-1]['exit']}
    for name,lo,hi in [('overlap',0,24),('new',24,192)]:
        missing=[i for i in range(lo,hi) if not files.get(str(i),[None])[0]]
        rows=[(t,rx,d) for i in range(lo,hi) if i not in missing for t,e,rx,d in files[str(i)][1]]
        groups=signals(rows,origin)
        valid=Counter((t//1000,d) for t,rx,d in rows if clock(t,rx))
        out=results[name]=dict(missing=missing,observed_hours=hi-lo-len(missing),
                               messages=len(rows),same_bar=sum(valid.values()),signed_seconds=len(valid),
                               observed_bursts=sum(bool(cascade(g)) for g in groups.values()))
        if name=='overlap':
            out.update(reference=sum(truth.values()),matched=sum((truth&valid).values()))
        if not missing:
            counts,path=replay(groups,data,origin)
            out.update(counts=counts,path=path,summary=summary(name,path))
            if name=='new':
                counts2,path2=replay(groups,data,origin,prior[-1]['exit'])
                out.update(continuation=summary('carry',path2),continuation_path=path2)
        print(name,{k:v for k,v in out.items() if not k.endswith('path')})
    return results

if __name__=='__main__':
    Path('results.json').write_text(json.dumps(main(),indent=2)+'\n')
