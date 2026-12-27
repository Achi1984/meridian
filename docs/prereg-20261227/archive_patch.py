"""Private archive inventory expansion. No network or trading logic."""
import calendar
import csv
import hashlib
import io
import json
import shutil
import sys
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).parent
PRIOR = 'f306f68a0b96b799f1ab17112fb136b48bb1f1629fa0a5ccc66f8e88c464b50b'
BOUND = 1796083200000
BASE = 'https://data.binance.vision/data/futures/um/'
MANIFEST = 'archive_manifest.json'


def check(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def proof(name):
    is_metric = name.startswith('metrics-')
    original = ('ALGOUSDT-' if is_metric else '') + name
    pin = dict(reversed(l.split()) for l in
               (HERE/'archive_pins.sha256').read_text().splitlines())[original]
    folder = 'daily/metrics/ALGOUSDT/' if is_metric else 'monthly/klines/BTCUSDT/15m/'
    return original, pin, BASE + folder + original + '.CHECKSUM'


def sidecar(p):
    return p.with_suffix('.sha256') if p.name.startswith('metrics-') else Path(str(p)+'.CHECKSUM')


def grid(start, step, count, values):
    check(start > 0 and start+step*count <= BOUND, 'outside development window')
    check(sorted(values) == list(range(start,start+step*count,step)), 'calendar gap or duplicate')


def inspect(p):
    original, pin, url = proof(p.name)
    check(digest(p)==pin and sidecar(p).read_text().split()==[pin,original], 'provider mismatch')
    with zipfile.ZipFile(p) as z:
        check(z.namelist()==[original[:-4]+'.csv'] and z.infolist()[0].file_size<10000000,'ZIP members')
        rows=list(csv.reader(io.StringIO(z.read(z.namelist()[0]).decode())))
    header=rows.pop(0)
    check(all(len(x)==len(header) for x in rows),'row format')
    if p.name.startswith('metrics-'):
        start=datetime.strptime(p.name,'metrics-%Y-%m-%d.zip').replace(tzinfo=timezone.utc)
        check(header[:2]==['create_time','symbol'] and all(x[1]=='ALGOUSDT' for x in rows),'wrong symbol')
        times=[int(datetime.strptime(x[0],'%Y-%m-%d %H:%M:%S').replace(tzinfo=timezone.utc).timestamp()*1000) for x in rows]
        step,count = 300000,288
    else:
        start=datetime.strptime(p.name,'BTCUSDT-15m-%Y-%m.zip').replace(tzinfo=timezone.utc)
        times=[int(x[0]) for x in rows]
        step,count=900000,calendar.monthrange(start.year,start.month)[1]*96
        check(header[0]=='open_time' and times==sorted(times) and
              all(int(x[6])==int(x[0])+step-1 for x in rows),'invalid klines')
    grid(int(start.timestamp()*1000),step,count,times)
    return dict(sha256=pin, extract_sha256=pin, rows=count, gaps=0,
                first_ms=min(times),last_ms=max(times),source_ordered=times==sorted(times),
                columns=header,checksum_url=url,checked_on='2026-12-27')


def validate(root, expected):
    m=root/MANIFEST
    check(m.is_file() and not m.is_symlink() and digest(m)==expected,'manifest')
    data=json.loads(m.read_text())
    check(data['cutoff_exclusive_ms']==BOUND and data['timezone']=='UTC','UTC cutoff')
    seen={MANIFEST}
    for r in data['files']:
        name=r['source']
        p=root/name
        check(name not in seen and not p.is_symlink() and p.resolve().is_relative_to(root.resolve())
              and 0<r['first_ms']<=r['last_ms']<BOUND and r['rows']>0 and
              digest(p)==r['extract_sha256'],name)
        seen.add(name)
        if p.suffix=='.zip':
            q=sidecar(p)
            check(not q.is_symlink() and q.read_text().split()[0]==r['sha256']==r['extract_sha256'],name)
            seen.add(q.relative_to(root).as_posix())
        if 'checksum_url' in r:
            check(r==dict(source=name,**inspect(p)),'new record mismatch')
    check(all(not p.is_symlink() for p in root.rglob('*')), 'links')
    check(seen=={p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()}, 'unexpected path')
    return data


def build(base, raw, target):
    check(not target.exists() and not target.resolve().is_relative_to(base.resolve()), 'fresh target required')
    d=validate(base,PRIOR)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        stage=Path(tmp)/'cut'
        shutil.copytree(base,stage)
        for key,folder in [('missing_months','m19185'),('missing_checksums','m194ctx')]:
            for n in d[key]:
                original,pin,_=proof(n)
                p=stage/folder/n
                check(not p.exists() and not sidecar(p).exists(),'would overwrite')
                shutil.copyfile(raw/original,p)
                shutil.copyfile(raw/(original+'.CHECKSUM'),sidecar(p))
                d['files'].append(dict(source=f'{folder}/{n}',**inspect(p)))
            d[key]=[]
        d['files'].sort(key=lambda row:row['source'])
        d.update(prior_manifest_sha256=PRIOR,status='nine_inventory_gaps_closed_review_pending')
        (stage/MANIFEST).write_text(json.dumps(d,sort_keys=True,separators=(',',':'))+'\n')
        summary=dict(manifest_sha256=digest(stage/MANIFEST),total=len(d['files']),
                     prior=PRIOR,added=[x for x in d['files'] if 'checksum_url' in x])
        check(summary['total']==577 and len(summary['added'])==9, 'count')
        validate(stage,summary['manifest_sha256'])
        stage.rename(target)
    return summary


if __name__=='__main__':
    if len(sys.argv)==2:
        expected=json.loads((HERE/'archive_summary.json').read_text())['manifest_sha256']
        print(len(validate(Path(sys.argv[1]),expected)['files']),'objects verified')
    elif len(sys.argv)==4:
        print(json.dumps(build(*map(Path,sys.argv[1:])),indent=2,sort_keys=True))
    else:
        raise SystemExit('archive_patch.py BASE PROVIDER_INPUT NEW_FOLDER | ARCHIVE')
