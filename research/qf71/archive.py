"""Audit trusted scheduled runs only. Aggregate closed UTC days."""
import datetime as dt
import gzip
import io
import json
import os
import subprocess
import sys
import zipfile
from quality import MIN, select, report

DAY=1440*MIN
REPO='Achi1984/meridian'


def api(path):
    return subprocess.check_output(['gh','api','repos/'+REPO+'/actions/'+path])


def runs():
    for page in range(1,11):
        items=json.loads(api('workflows/qf71.yml/runs?event=schedule&branch=main&per_page=100&page='+str(page)))['workflow_runs']
        for run in items:
            if (run['head_branch']=='main' and run['event']=='schedule'
                    and run['head_repository']['full_name']==REPO and run['run_attempt']==1
                    and run['status']=='completed'):
                yield run
        if len(items)<100:
            break


def member(a,name):
    with zipfile.ZipFile(io.BytesIO(api('artifacts/%d/zip'%a['id']))) as z:
        if z.getinfo(name).file_size>256*1024**2:
            raise ValueError('oversized')
        return z.read(name)


def collect(until):
    # Re-read overlapping runs since the most recent complete audit.
    since=until-30*DAY
    checkpoint=False
    for run in runs():
        at=int(dt.datetime.fromisoformat(run['created_at'].replace('Z','+00:00')).timestamp()*1000)
        if at<since:
            break
        source=str(run['id'])+'-1'
        for a in json.loads(api('runs/%d/artifacts'%run['id']))['artifacts']:
            if a['expired']:
                continue
            if not checkpoint and a["name"]=="audit-"+source and run['conclusion']=='success':
                with gzip.GzipFile(fileobj=io.BytesIO(member(a,'history.gz'))) as f:
                    cutoff=json.loads(next(f))['until']
                    if cutoff>until or cutoff%DAY:
                        raise ValueError('bad checkpoint')
                    checkpoint=True
                    since=max(since,cutoff-2*DAY)
                    for line in f:
                        yield json.loads(line)
                # Earlier samples can straddle the prior day's boundary.
                break
            if a['name']=='qf71-'+source:
                for line in member(a,'samples.jsonl').splitlines():
                    row=json.loads(line)
                    if row['source']!=source:
                        raise ValueError('invalid provenance')
                    if row['ms']<until:
                        yield row


def audit(until):
    chosen,dups=select(collect(until))
    result=report(chosen.values(),until)
    result['overlap_including_checkpoint']=dups
    with gzip.open('history.gz','wt') as f:
        print(json.dumps(dict(until=until)),file=f)
        for t in sorted(chosen):
            print(json.dumps(chosen[t],separators=(',',':'),allow_nan=False),file=f)
    with open('report.json','w') as f:
        json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(result))


if __name__=='__main__':
    if len(sys.argv)==2:
        with open(sys.argv[1]) as f:
            rows=list(map(json.loads,f))
        if not rows:
            raise ValueError('empty sample')
        from quality import check
        print(json.dumps(dict(samples=len(rows),errors=[check(r) for r in rows])))
    elif os.environ.get('GITHUB_EVENT_NAME')=='schedule' and os.environ.get('GITHUB_REF')=='refs/heads/main':
        audit(int(dt.datetime.now(dt.timezone.utc).timestamp()*1000)//DAY*DAY)
    else:
        raise ValueError('scheduled audit only')
