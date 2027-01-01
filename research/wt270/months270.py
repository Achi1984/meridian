"""One chronological validation; keep all seeds, trade intervals and gaps visible."""
import json,sys
from itertools import groupby
from collections import Counter
from inputs270 import ORIGIN,START,END,DAY,BAR,Path
from archive270 import H
from review270 import write,utc
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'wt240'))
from validate import signals,replay,clock,cascade
from report import summary
from oracles.hold270_ref import choose

def interval_rows(files,base,limit):
    for i in range((limit-base)//H):
        key=base+i*H
        sha,values=files.get(str(i),(None,'absent'))
        if not sha:
            yield key,None,[],str(values)
            continue
        if not (len(sha)==64 and isinstance(values,list)):
            raise ValueError('bad source')
        if any(not key<=rx<key+H or d not in (-1,1) for t,e,rx,d in values):
            raise ValueError('misaligned record')
        yield key,sha,[(t,rx,d) for t,e,rx,d in values],''

def check_ledger(groups,market):
    counts,path=replay(groups,market,ORIGIN)
    all_rows=[]
    for k,item in sorted(groups.items()):
        if cascade(item):
            _,single=replay({k:item},market,ORIGIN)
            all_rows.extend(single)
    assert len(all_rows)==counts.get('confirmed',0)
    selected=choose([(x['t'],x['exit']) for x in all_rows])
    assert [all_rows[i] for i in selected]==path
    return counts,path,all_rows

def grouped(hours):
    # Split on unknown hours and never compound across gaps.
    for covered,block in groupby(hours,key=lambda x:bool(x[1])):
        if covered:yield list(block)

def run():
    data=json.loads(Path('context.json').read_text())
    hours=[]
    refs={}
    for m,start,stop in [(10,START,START+31*DAY),(11,START+31*DAY,END)]:
        files=json.loads(Path(f'hours{m}.json').read_text())
        month=list(interval_rows(files,start,stop))
        hours.extend(month)
        true=Counter(map(tuple,data['ref'][str(m)]))
        seen=Counter((t//1000,d) for h,sha,rows,err in month[:24] for t,rx,d in rows if clock(t,rx))
        refs[m]=dict(tardis=sum(true.values()),alternative=sum(seen.values()),matched=sum((true&seen).values()),
                     missing_hours=sum(not sha for h,sha,rows,err in month[:24]))
    assert len(hours)==1464 and all(h==START+i*H for i,(h,*_) in enumerate(hours))
    coverage=[dict(utc=utc(h),sha256=sha,events=len(rows) if sha else None,
                   usable=sum(clock(t,rx)!=None for t,rx,d in rows) if sha else None,error=err)
              for h,sha,rows,err in hours]
    write('coverage.csv',coverage)
    report=dict(hours=len(hours),missing=[x['utc'] for x in coverage if not x['sha256']],
                messages=sum(len(x[2]) for x in hours),usable=sum(x['usable'] or 0 for x in coverage),
                control=refs,blocks=[])
    trades=[]
    candidates=[]
    for seq,block in enumerate(grouped(hours)):
        rows=[row for h,sha,items,err in block for row in items]
        groups=signals(rows,ORIGIN)
        counts,path,all_rows=check_ledger(groups,data)
        info=dict(begin=utc(block[0][0]),until=utc(block[-1][0]+H),hours=len(block),counts=counts,
                  result=summary(f'block{seq}',path))
        report['blocks'].append(info)
        accepted=set(r['t'] for r in path)
        for r in all_rows:
            candidates.append(dict(block=seq,t=r['t'],exit=r['exit'],accepted=int(r['t'] in accepted)))
        equity=150.
        for r in path:
            equity*=1+r['r']
            trades.append(dict(block=seq,entry=utc(r['t']),exit_bar=utc(r['exit']),direction=r['d'],
                               status=r['status'],net=r['r'],double=r['z'],triple=2*r['z']-r['r'],equity=equity))
        if not report['missing']:
            edge=START+31*DAY
            report['months']=[summary(label,[r for r in path if a<=r['t']<b]) for label,a,b in
                              [('Oct',START,edge),('Nov',edge,END),('Dec',END,END+DAY)]]
            report['carried']=[r for r in path if r['t']<edge<=r['exit']]
            report['existing']=[r['t'] for r in path if (r['t']-2*BAR-START)//DAY in (0,31)]
    if trades:write('trades.csv',trades)
    if candidates:write('opportunities.csv',candidates)
    Path('months.json').write_text(json.dumps(report,indent=2)+'\n')
    Path('sources.json').write_text(json.dumps(data['files'],sort_keys=True,indent=2)+'\n')
    print(json.dumps(report)[:1800])

if __name__=='__main__':run()
