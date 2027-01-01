"""One private data directory per study. Linux, local filesystem."""
import argparse
import csv
import fcntl
import gzip
import hashlib
import json
from pathlib import Path
import sqlite3
import time

from websockets.exceptions import WebSocketException
from feed import messages, now
from pipeline import Engine, START, SPLIT, END, MIN, FIELDS


def lock_code(root, create):
    files = ('collector.py','feed.py','pipeline.py','execution.py')
    digest = {f: hashlib.sha256(Path(__file__).with_name(f).read_bytes()).hexdigest()
              for f in files}
    path = root/'freeze.json'
    if create and not path.exists() and now() < START:
        with path.open('x') as out:
            json.dump(dict(time=now(), files=digest), out)
    record = json.loads(path.read_text())
    if record['files'] != digest or record['time'] >= START:
        raise ValueError('freeze')


def capture(root, db, stop):
    def save(row):
        with db:
            db.execute('INSERT INTO samples VALUES (?,?)',
                       (row['minute'], json.dumps(row, allow_nan=False)))

    while now() < stop:
        feed = messages()
        raw = engine = hour = None
        try:
            for t, e in feed:
                if t >= stop:
                    break
                if engine is None:
                    engine = Engine(t, save)
                if hour != t//3600000:
                    if raw:
                        raw.close()
                    hour = t//3600000
                    raw = gzip.open(root/f'{t}.jsonl.gz','xt', compresslevel=2)
                print(json.dumps([t,e], separators=(',',':')), file=raw)
                engine.push(t,e)
        except (ValueError, KeyError, TypeError, OSError, WebSocketException) as exc:
            print(now(), 'reset', type(exc).__name__, str(exc)[:100], flush=True)
            if isinstance(exc, OSError) and exc.filename:
                raise
            time.sleep(2)
        finally:
            feed.close()
            if raw:
                raw.close()


def export(db, out, until):
    if now() < until:
        raise ValueError('period incomplete')
    writer = csv.DictWriter(out, fieldnames=FIELDS)
    writer.writeheader()
    for m in range(START, until, MIN):
        hit = db.execute('SELECT data FROM samples WHERE minute=?',(m,)).fetchone()
        writer.writerow(json.loads(hit[0]) if hit else dict(minute=m, valid=0, reason='gap'))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=['record','smoke','fit','all'])
    parser.add_argument('directory',type=Path)
    opt = parser.parse_args()
    root = opt.directory
    smoke = opt.mode == 'smoke'
    root.mkdir(exist_ok=not smoke, parents=True)
    if smoke:
        (root/'SMOKE').touch()
    elif (root/'SMOKE').exists():
        raise ValueError('smoke only')
    if opt.mode in ('fit','all'):
        lock_code(root, False)
        with sqlite3.connect((root/'rows.db').resolve().as_uri()+'?mode=ro', uri=True) as db:
            until = SPLIT if opt.mode == 'fit' else END
            if now() < until:
                raise ValueError('too early')
            with (root/(opt.mode+'.csv')).open('x') as out:
                export(db,out,until)
        return
    with (root/'writer.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if not smoke:
            lock_code(root, True)
            while now() < START:
                time.sleep(min(60, max(0,(START-now())/1000)))
        with sqlite3.connect(root/'rows.db') as db:
            db.execute('CREATE TABLE IF NOT EXISTS samples(minute INTEGER PRIMARY KEY,data TEXT)')
            capture(root, db, now()+215000 if smoke else END)
            print('saved rows',db.execute('SELECT count(*) FROM samples').fetchone()[0])


if __name__ == '__main__':
    main()
