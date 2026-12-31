"""Read only first-attempt scheduled main artifacts. No extraction to disk."""
import datetime as dt
import io
import json
import subprocess
import zipfile
from report import summarize, MIN

REPO='Achi1984/meridian'
DAY=1440*MIN


def api(path):
    return subprocess.check_output(['gh','api','repos/'+REPO+'/actions/'+path])


def collect(begin,end):
    runs=json.loads(api('workflows/qf81.yml/runs?event=schedule&branch=main&per_page=100'))['workflow_runs']
    for run in runs:
        at=int(dt.datetime.fromisoformat(run['created_at'].replace('Z','+00:00')).timestamp()*1000)
        if (at<begin-DAY or at>=end or run['head_branch']!='main' or run['event']!='schedule'
                or run['head_repository']['full_name']!=REPO or run['run_attempt']!=1
                or run['status']!='completed'):
            continue
        source=str(run['id'])+'-1'
        for a in json.loads(api('runs/%d/artifacts'%run['id']))['artifacts']:
            if a['expired'] or a['name']!='qf81-'+source:
                continue
            with zipfile.ZipFile(io.BytesIO(api('artifacts/%d/zip'%a['id']))) as z:
                if z.getinfo('shadow.jsonl').file_size>8*1024**2:
                    raise ValueError('oversized')
                for line in z.read('shadow.jsonl').splitlines():
                    row=json.loads(line)
                    if row['source']!=source:
                        raise ValueError('source mismatch')
                    if begin<=row['ms']<end:
                        yield row


if __name__=='__main__':
    end=int(dt.datetime.now(dt.timezone.utc).timestamp()*1000)//DAY*DAY
    begin=end-2*DAY
    print(json.dumps(summarize(collect(begin,end),begin,end),allow_nan=False))
