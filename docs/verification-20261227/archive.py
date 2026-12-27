"""Private archive staging only. No strategy imports, calculations or networking."""
import csv, hashlib, io, json, shutil, sys, tempfile, zipfile
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

BOUND = 1796083200000
DAY = 86400000
Q = 900000
UTC = timezone.utc


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def millis(text):
    d = datetime.fromisoformat(text)
    return int((d if d.tzinfo else d.replace(tzinfo=UTC)).timestamp()*1000)


def stats(times, step=None):
    x = np.asarray(times)
    require(x.ndim == 1 and x.dtype.kind=='i' and len(x)>0, 'empty or invalid time series')
    require(0 < x[0] <= x[-1] < BOUND and np.all(x[1:] > x[:-1]), 'timestamp order or cutoff')
    gaps = None
    if step:
        require(np.all(x % step == 0) and x[-1]+step <= BOUND, 'unaligned bar')
        gaps = int((x[-1]-x[0])//step+1-len(x))
    return dict(first_ms=int(x[0]),last_ms=int(x[-1]),rows=len(x),gaps=gaps)


def unique_pairs(items):
    result = {}
    for k,v in items:
        require(k not in result, 'duplicate JSON key')
        result[k]=v
    return result


def extract(p, q):
    if p.suffix=='.csv':
        with p.open(newline='') as f:
            reader=csv.reader(f)
            columns=next(reader)
            rows=[r for r in reader if millis(r[0]) < BOUND]
        require(all(len(r)==len(columns) for r in rows), 'CSV shape')
        info=stats([millis(r[0]) for r in rows])
        with q.open('w',newline='') as f:
            csv.writer(f,lineterminator='\n').writerows([columns]+rows)
    elif p.suffix=='.parquet':
        columns=['date','ticker','open','close','adj_close']
        a=pq.read_table(p,columns=columns,filters=[('date','>=',datetime(2013,1,1)),
            ('date','<',datetime(2026,12,1)),('ticker','in',['SPY','QQQ','GLD'])])
        a=a.sort_by([('ticker','ascending'),('date','ascending')]).combine_chunks().replace_schema_metadata()
        t=a.column('date').to_numpy().astype('datetime64[ms]').astype('int64')
        groups = [stats(t[a['ticker'].to_numpy()==k]) for k in ['SPY','QQQ','GLD']]
        info=dict(rows=len(t),first_ms=int(t.min()),last_ms=int(t.max()),gaps=None,groups=groups)
        pq.write_table(a,q,compression='NONE')
    elif p.suffix=='.npz':
        with np.load(p,allow_pickle=False) as a:
            columns=a.files
            x=a['time']
            require(np.all(x[1:]>x[:-1]), 'timestamp order')
            n=int(np.searchsorted(x,BOUND))
            info=stats(x[:n],60000 if '_1m' in p.name else Q)
            data={k:a[k] for k in columns}
            require(all(v.shape==x.shape for v in data.values()), 'NPZ shape')
            np.savez(q,**{k:v[:n] for k,v in data.items()})
    elif p.suffix=='.json':
        obj=json.loads(p.read_bytes(),object_pairs_hook=unique_pairs)
        path=isinstance(obj,list)
        bars=[b for b in (obj if path else obj['bars']) if b['time']<BOUND]
        info=stats([b['time'] for b in bars],60000 if path else Q)
        columns=list(bars[0])
        require(all(b.keys()==bars[0].keys() for b in bars), 'bar shape')
        out=bars
        if not path:
            rates={k:v for k,v in obj['rates'].items() if int(k)<BOUND}
            info['funding']=stats(sorted(map(int,rates)))
            out=dict(bars=bars,rates=rates)
        q.write_text(json.dumps(out,sort_keys=True,separators=(',',':'),allow_nan=False))
    elif p.suffix=='.zip':
        metric=p.name.startswith('metrics-')
        check=p.with_suffix('.sha256') if metric else Path(str(p)+'.CHECKSUM')
        require(digest(p)==check.read_text().split()[0], 'ZIP checksum')
        with zipfile.ZipFile(p) as z:
            require(len(z.infolist())==1 and z.infolist()[0].file_size<10000000,'ZIP members')
            rows=list(csv.reader(io.StringIO(z.read(z.namelist()[0]).decode())))
        columns=rows.pop(0) if not rows[0][0].isdigit() else ['open_time','open','high','low','close','volume','close_time','quote_volume','trades','buy','quote_buy','ignore']
        step=300000 if metric else None if 'fundingRate' in p.name else DAY if '-1d-' in p.name else Q
        tt=[millis(r[0]) if metric else int(r[0]) for r in rows]
        info=stats(sorted(tt) if metric else tt,step)
        info['source_ordered']=tt==sorted(tt)
        if step in (Q,DAY):
            require(all(int(r[6])==int(r[0])+step-1 for r in rows),'close timestamps')
        shutil.copyfile(p,q)
        shutil.copyfile(check,q.parent/check.name)
    else:
        raise ValueError(p)
    return dict(columns=columns,**info)


def build(re_dir,m_dir,scope,target):
    require(not target.exists(),'destination exists')
    lines=scope.read_text().splitlines()
    pins={r['source']:r['sha256'] for r in csv.DictReader(lines[lines.index('source,sha256,last_date_utc,scope'):])}
    require(len(pins)==16,'scope')
    files={name:(m_dir if '/' in name else re_dir)/name for name in pins}
    missing=[]; quarantined=[]
    for year in (2022,2023):
        for month in range(1,13):
            for sym in ['BTC','ETH','ADA','DOGE','SOL','XRP']:
                key=f'{sym}USDT-15m-{year}-{month:02}.zip'
                options=['m195relative/cache/perp-'+key,'m19185/'+key,'m19170/perp-'+key]
                f=next((k for k in options if (m_dir/k).exists()),None)
                if f: files[f]=m_dir/f
                else: missing.append(key)
                if sym in ('BTC','ETH'):
                    f=f'm19185/phase/{sym}USDT-1d-{year}-{month:02}.zip'
                    files[f]=m_dir/f
                if sym!='BTC':
                    f=f'm19185/{sym}USDT-fundingRate-{year}-{month:02}.zip'
                    files[f]=m_dir/f
    for pattern in ['m194ctx/metrics-*.zip','m195/paths/*.json','m19185/*USDT-15m-2022-??-??.zip']:
        for p in m_dir.glob(pattern):
            if p.name.startswith('metrics-') and p.name>='metrics-2026-12-01.zip':continue
            if p.suffix=='.json' and int(p.stem)>=BOUND:continue
            if p.name.startswith('metrics-') and not p.with_suffix('.sha256').exists():
                quarantined.append(p.name);continue
            files[p.relative_to(m_dir).as_posix()]=p
    manifest=dict(cutoff_exclusive_ms=BOUND,timezone='UTC',rights='unverified',files=[],
                  missing_months=missing,missing_checksums=sorted(quarantined),numpy=np.__version__,pyarrow=pa.__version__,
                  status='partial_unreviewed')
    with tempfile.TemporaryDirectory(dir=target.parent) as temp:
        dest=Path(temp)/'data'
        for name,p in sorted(files.items()):
            require(not Path(name).is_absolute() and '..' not in Path(name).parts,'relative path')
            sha=digest(p)
            if name in pins: require(sha==pins[name],name)
            q=dest/name
            q.parent.mkdir(parents=True,exist_ok=True)
            try:
                meta=extract(p,q)
            except Exception as e:
                raise ValueError(name) from e
            manifest['files'].append(dict(source=name,sha256=sha,extract_sha256=digest(q),**meta))
        (dest/'archive_manifest.json').write_text(json.dumps(manifest,sort_keys=True,separators=(",",":"))+'\n')
        dest.rename(target)
    return manifest


def summary(target,scope):
    path=target/'archive_manifest.json'
    obj=json.loads(path.read_text())
    lines=scope.read_text().splitlines()
    names={r['source'] for r in csv.DictReader(lines[lines.index('source,sha256,last_date_utc,scope'):])}
    full=obj.pop('files')
    obj.update(total_files=len(full),full_manifest_sha256=digest(path),
               unordered_metric_zips=sum(r.get('source_ordered') is False for r in full),
               files=[r for r in full if r['source'] in names])
    return json.dumps(obj,sort_keys=True,indent=2)+'\n'


if __name__=='__main__':
    m=build(*map(Path,sys.argv[1:5]))
    if len(sys.argv)==6:
        with Path(sys.argv[5]).open('x') as out:
            out.write(summary(Path(sys.argv[4]),Path(sys.argv[3])))
    print(len(m['files']),m['status'],'missing months',len(m['missing_months']))
