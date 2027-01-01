"""Lossless archive for completed QT221 gzip segments. No source deletion."""
import argparse
import bz2
import gzip
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile
from time import perf_counter_ns

MAX = 1024 * 1024


def lines(stream):
    while True:
        line = stream.readline(MAX+1)
        if not line:
            break
        if len(line) > MAX or not line.endswith(b'\n'):
            raise ValueError('oversized or partial line')
        yield line


def record(line):
    row = json.loads(line)
    if (type(row) is not list or len(row) != 2 or type(row[0]) is not int
            or row[0] < 0 or type(row[1]) is not dict):
        raise ValueError('bad record')
    return row


def encode(source, out):
    digest = sha256()
    n = 0
    last = -1
    for line in lines(source):
        stamp, _ = record(line)
        if stamp < last:
            raise ValueError('clock')
        last = stamp
        digest.update(line)
        out.write(line)
        n += 1
    if not n:
        raise ValueError('empty source')
    meta = dict(format='qt241-v1', count=n, sha256=digest.hexdigest())
    out.write(json.dumps(meta,sort_keys=True).encode()+b'\n')
    return meta


def decode(stream):
    digest = sha256()
    n = 0
    iterator = lines(stream)
    pending = next(iterator, None)
    for line in iterator:
        digest.update(pending)
        n += 1
        yield pending
        pending = line
    if not n or json.loads(pending) != dict(format='qt241-v1',count=n,sha256=digest.hexdigest()):
        raise ValueError('missing or invalid trailer')


def archive(path, target):
    """Atomic no-clobber publication only after independent verification."""
    target = Path(target)
    with tempfile.NamedTemporaryFile(dir=target.parent) as tmp:
        with gzip.open(path,'rb') as src, bz2.open(tmp,'wb',compresslevel=9) as out:
            meta = encode(src,out)
        tmp.flush()
        os.fsync(tmp.fileno())
        with bz2.open(tmp.name,'rb') as src:
            check = sha256()
            for line in decode(src):
                check.update(line)
        if check.hexdigest() != meta['sha256']:
            raise ValueError('verification')
        os.link(tmp.name,target)
    return meta


def replay(paths, timings=None):
    """Supply segments of a single uninterrupted session in order."""
    from pipeline import Engine
    rows = sha256()
    n = valid = events = 0
    engine = None

    def save(row):
        nonlocal n,valid
        rows.update(json.dumps(row,sort_keys=True,allow_nan=False).encode()+b'\n')
        n += 1
        valid += row['valid']

    for path in paths:
        raw = str(path).endswith('.gz')
        with (gzip.open if raw else bz2.open)(path,'rb') as src:
            for line in (lines if raw else decode)(src):
                t,e = record(line)
                if engine is None:
                    engine = Engine(t,save)
                start = perf_counter_ns()
                engine.push(t,e)
                if timings is not None:
                    timings.append(perf_counter_ns()-start)
                events += 1
    if not events:
        raise ValueError('empty session')
    return dict(events=events,rows=n,valid=valid,rows_sha256=rows.hexdigest())


def smoke(folder):
    """Optional finite public diagnostic. No inputs to the formal study."""
    from feed import messages
    from time import monotonic
    folder = Path(folder)
    folder.mkdir(exist_ok=False)
    (folder/'SMOKE').touch()
    source = folder/'capture.gz'
    target = folder/'capture.bz2'
    feed = messages()
    try:
        until = monotonic()+215
        with gzip.open(source,'xt',compresslevel=2) as out:
            for t,event in feed:
                print(json.dumps([t,event],separators=(',',':')),file=out)
                if monotonic() >= until:
                    break
    finally:
        feed.close()
    archive(source,target)
    result = replay([source])
    if result != replay([target]):
        raise ValueError('replay mismatch')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest='mode',required=True)
    pack = sub.add_parser('pack')
    pack.add_argument('source')
    pack.add_argument('target')
    sub.add_parser('replay').add_argument('segments',nargs='+')
    sub.add_parser('smoke').add_argument('directory')
    args = parser.parse_args()
    if args.mode == 'pack':
        result = archive(args.source,args.target)
    elif args.mode == 'smoke':
        result = smoke(args.directory)
    else:
        result = replay(args.segments)
    print(json.dumps(result,indent=2))
