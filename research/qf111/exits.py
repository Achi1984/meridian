"""Read-only QF111-120 exit study. No change to reservation or account state."""
from collections import Counter
import datetime as dt
from decimal import Decimal
import io
import json
import math
from pathlib import Path
import sys
import time
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'qf101'))
import reserve
from depth import SPEC
from events import MIN, choose, journal, reconcile
from archive import api, REPO, DAY
from pair import asset
import ledger
from quotes import compare_quotes


def inputs(begin,end):
    """Use scheduled first attempts only. Keep overlaps for book chronology."""
    rows=[]
    books=[]
    for name in ('qf81','qf71'):
        runs=json.loads(api(f'workflows/{name}.yml/runs?event=schedule&branch=main&per_page=100'))['workflow_runs']
        for run in runs:
            at=int(dt.datetime.fromisoformat(run['created_at'].replace('Z','+00:00')).timestamp()*1000)
            if (at<begin-DAY or at>=end or run['head_branch']!='main'
                    or run['head_repository']['full_name']!=REPO or run['event']!='schedule'
                    or run['run_attempt']!=1 or run['status']!='completed'):
                continue
            source=str(run['id'])+'-1'
            for a in json.loads(api('runs/%d/artifacts'%run['id']))['artifacts']:
                if a['expired'] or a['name']!=name+'-'+source:
                    continue
                raw=api('artifacts/%d/zip'%a['id'])
                with zipfile.ZipFile(io.BytesIO(raw)) as z:
                    files=[('samples.jsonl',books)] if name=='qf71' else [('shadow.jsonl',rows)]
                    if name=='qf81' and 'exit-books.jsonl' in z.namelist():
                        files.append(('exit-books.jsonl',books))
                    for file,dest in files:
                        if z.getinfo(file).file_size>8*1024**2:
                            raise ValueError('oversize')
                        for line in z.read(file).splitlines():
                            r=json.loads(line)
                            if r['source']!=source:
                                raise ValueError('artifact provenance')
                            if begin<=r['ms']<end:
                                dest.append(r)
    return rows,books


def detection(e,t,selected):
    arm=e['arm']
    early=e['model_seen']
    slot=early//MIN*MIN
    if not e['provisional']:
        return 'catchup'
    if any('gap' in selected.get(i,{}).get('arms',{}).get(arm,{'gap':True})
           for i in range(e['bar'],slot+MIN,MIN)):
        return 'gap_before_detection'
    v=selected[slot]['arms'][arm]
    event,=[x for x in v['events'] if x['action']=='exit' and x['side']==t['side']
            and x['at']==e['bar']]
    if event.get('reason','time')!=t['reason']:
        return 'reason_changed'
    previous=selected.get(slot-MIN,{}).get('arms',{}).get(arm,{})
    p=previous.get('position')
    if (not p or (p['start'],p['side'])!=(t['start'],t['side'])
            or not all(math.isclose(p[k],t[k],rel_tol=1e-10) for k in ('entry','qty'))):
        return 'unverified_prior_position'
    if t['entry_known'] is None or t['entry_known']>=early:
        return 'entry_not_reported'
    return 'early'


def compare(trades,opens,pins,rows,books,begin,end):
    decisions=reserve.compare(trades,opens)['decisions']
    sizes={(x['arm'],x['start']):x['reserved'] for x in decisions}
    selected,_=choose(rows,begin,end)
    summary=reconcile(journal(trades,opens),rows,begin,end)
    lookup={(t['arm'],t['exit_bar_ms'],t['side']):t for t in trades}
    results=[]
    for event in summary['events']:
        if event['action']!='exit':
            continue
        e=dict(event)
        results.append(e)
        if e['status']!='observed_before_receipt':
            continue
        a,side=e['arm'],e['position_side']
        t=lookup[a,e['bar'],side]
        rx,late=e['model_seen'],e['journal_seen']
        n=sizes[a,t['start']]
        count=int(Decimal(str(n))//(Decimal(str(t['entry']))*SPEC[a][1]))
        e.update(lead_ms=late-rx,reason=t['reason'],position_start=t['start'],
                 reserved=n,contracts=count,clock=t['clock'])
        e['status']=detection(e,t,selected)
        if e['status']!='early':
            continue
        if not count:
            e['status']='no_reserved_lot'
            continue
        e['quotes']=compare_quotes(books,a,side,count,rx,late)

    # A joint ALGO book cannot be consumed twice. Suppress both comparisons
    # rather than granting priority by arbitrary iteration order.
    counts={}
    for mode in ('strict','diagnostic'):
        users=Counter()
        for e in results:
            if 'quotes' in e:
                q=e['quotes'][mode]
                for leg in ('early','late'):
                    req=q[leg].get('asof')
                    if req is not None:
                        users[asset(e['arm']),req]+=1
        counts[mode]=0
        for e in results:
            if 'quotes' not in e:
                continue
            q=e['quotes'][mode]
            if q['status']=='paired' and any(users[asset(e['arm']),q[k]['asof']]>1 for k in ('early','late')):
                q.update(status='shared_book',net_delta=None)
            counts[mode]+=int(q['status']=='paired')
    return dict(pins=pins,begin=begin,end=end,shadow_minutes=len(selected),
                missing=summary['missing'],arm_gaps=summary['arm_gaps'],
                book_samples=len(books),exits=results,paired=counts,
                actual_fills=None,verified_return=None)


if __name__=='__main__':
    end=time.time_ns()//1000000//MIN*MIN
    begin=end-2*DAY
    snapshot=ledger.snapshot()
    rows,books=inputs(begin,end) if '--archive' in sys.argv else ([],[])
    print(json.dumps(compare(*snapshot,rows,books,begin,end),allow_nan=False,indent=2))
