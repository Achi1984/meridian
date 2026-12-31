"""Read-only paper diagnostics. QF81 is never fed to the QF71 evaluator."""
import argparse
import datetime as dt
import io
import json
import math
import zipfile
import budget
import ledger
from events import MIN, ARMS, choose, journal, latency, reconcile, outstanding, receipt_peak
from archive import api, collect
from quality import check, minute, advance, select, report
from pair import FIRST

DAY=1440*MIN


def shadow_rows(begin,end):
    runs=json.loads(api('workflows/qf81.yml/runs?event=schedule&branch=main&per_page=100'))['workflow_runs']
    for run in runs:
        stamp=int(dt.datetime.fromisoformat(run['created_at'].replace('Z','+00:00')).timestamp()*1000)
        if (stamp<begin-DAY or stamp>=end or run['head_branch']!='main'
                or run['head_repository']['full_name']!=ledger.REPO or run['event']!='schedule'
                or run['run_attempt']!=1 or run['status']!='completed'):
            continue
        source=str(run['id'])+'-1'
        for a in json.loads(api('runs/%d/artifacts'%run['id']))['artifacts']:
            if a['expired'] or a['name']!='qf81-'+source:
                continue
            with zipfile.ZipFile(io.BytesIO(api('artifacts/%d/zip'%a['id']))) as z:
                if z.getinfo('shadow.jsonl').file_size>8*1024**2:
                    raise ValueError('oversize')
                for line in z.read('shadow.jsonl').splitlines():
                    r=json.loads(line)
                    if r['source']!=source:
                        raise ValueError('artifact provenance')
                    if begin<=r['ms']<end:
                        yield r


def moves(trades,opens,model,rows,begin,end):
    """Retrospective exposure only, on matching QF81 marks and positions."""
    book={(x['arm'],x['start']):x for x in trades+list(opens.values())}
    stats={k:dict(min_open=None,stress_peak=None,threshold_samples=0) for k in ('U','G')}
    count=0
    selected,_=choose(rows,begin,end)
    for t,r in sorted(selected.items()):
        active={x['arm']:x for x in model['allocations']
                if x['start']<=t and (x['end'] is None or t<x['end'])}
        if not active:
            continue
        rates={}
        for arm in ARMS:
            v=r['arms'][arm]
            if 'gap' in v or not t<=v['mark_ms']<=v['received']<t+MIN:
                break
            p=v['position']
            if arm not in active:
                if p is not None:
                    break
                continue
            x=book[arm,active[arm]['start']]
            if (not p or (p['start'],p['side'])!=(x['start'],x['side'])
                    or not all(math.isclose(x[f],p[f],rel_tol=1e-10) for f in ('entry','qty'))
                    or not math.isfinite(v['mark']) or v['mark']<=0):
                break
            rates[arm]=p['side']*(v['mark']/p['entry']-1)
        else:
            if r['arms']['ALGO-120']['mark']!=r['arms']['ALGO-240']['mark']:
                continue
            count+=1
            for k,s in stats.items():
                gross=math.fsum(x[k] for x in active.values())
                pnl={a:rates[a]*x[k] for a,x in active.items()}
                algo=math.fsum(pnl.get(a,0.) for a in ARMS[:2])
                total=math.fsum(pnl.values())
                s['min_open']=min(total,0.,s['min_open'] or 0.)
                s['stress_peak']=max(gross*.055,s['stress_peak'] or 0.)
                s['threshold_samples']+=int(min(algo,pnl.get('WLD',0.),total)<=-10)
    return dict(matched_active_minutes=count,conditional_before_costs=stats if count else None,
                eligible_for_qf71=False)


def forward(raw,end):
    selected,duplicates=select(r for r in raw if r['ms']<end)
    summary=report(selected.values(),end)
    summary['overlap_including_checkpoint']=duplicates
    # The validated report defines the first break. Never restart after it.
    stop=min(end,summary['first_failure'][0]) if summary['first_failure'] else end
    history={a:[] for a in ARMS}
    if stop>FIRST:
        for t,r in sorted(selected.items()):
            if t<FIRST and not check(r):
                advance(history,minute(r))
    summary['continuous_prefix']=budget.paired(
        (minute(selected[t]) for t in range(FIRST,stop,MIN)),history)
    return summary


def build(trades,opens,pins,window=None):
    legs=journal(trades,opens)
    model=budget.replay(trades,opens)
    out=dict(pins=pins,journal=trades,receipt_visibility=receipt_peak(trades,opens,model),closed=len(trades),opens=opens,latency=latency(legs),
             closed_model=budget.replay(trades),including_open=model,
             delayed_release=outstanding(trades,opens,model),
             totals={a:{f:math.fsum(x[f] for x in trades if x['arm']==a)
                        for f in ('fees','slippage','funding','net')} for a in ARMS},
             exchange_fills=None,shadow=None,forward=None)
    if window is not None:
        begin,end,rows,raw=window
        out['shadow']=reconcile(legs,rows,begin,end)
        out['shadow']['conditional_risk']=moves(trades,opens,model,rows,begin,end)
        out['forward']=forward(raw,end)
    return out


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--daily',action='store_true')
    args=cli.parse_args()
    snapshot=ledger.snapshot()
    window=None
    if args.daily:
        end=int(dt.datetime.now(dt.timezone.utc).timestamp()*1000)//DAY*DAY
        begin=end-2*DAY
        window=begin,end,list(shadow_rows(begin,end)),collect(end)
    result=build(*snapshot,window)
    print(json.dumps(result,allow_nan=False,indent=2))
