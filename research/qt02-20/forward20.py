"""Read-only comparison of matched QT01 model journals from a fixed close."""
import json
from pathlib import Path
import sqlite3
import sys
from datetime import date
from trader import VERSION, forward, replay
from study import MODELS, warnings
from itertools import accumulate


def read(path, symbol):
    db = sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro', uri=True)
    try:
        db.execute('BEGIN')
        cfg = json.loads(db.execute('SELECT config FROM qt01_meta WHERE id=1').fetchone()[0])
        if (cfg['version']!=VERSION or cfg['kind']!='model' or cfg['symbol']!=symbol
                or cfg['terminal'] or cfg['cost'] not in ('base','stress')):
            raise ValueError('incompatible research journal')
        rows = list(db.execute('SELECT day,payload FROM qt01_events ORDER BY day'))
    finally:
        db.close()
    events = [json.loads(payload) for _,payload in rows]
    cal = [date.fromisoformat(d) for d,_ in rows]
    bars = list(zip(cal,[e['close'] for e in events]))
    cal.append(date.fromisoformat(events[-1]['next_session']))
    if replay(cal,bars,cfg['cost'])!=events:
        raise ValueError('journal replay mismatch')
    return cfg,cal,events


def compare(left,right):
    a,ca,ea = read(left,MODELS[0])
    b,cb,eb = read(right,MODELS[1])
    if ca!=cb or a['cost']!=b['cost'] or a['freeze']!=b['freeze']:
        raise ValueError('different clocks, costs or freeze')
    freeze = a['freeze']
    out = dict(freeze=freeze,as_of=ea[-1]['date'],cost=a['cost'],research_only=True)
    paths = []
    for m,events in zip(MODELS,[ea,eb]):
        report = forward(events,freeze)
        xs = [e['equity'] for e in events if e['date']>=freeze]
        paths.append([v/xs[0] for v in xs])
        out[m] = dict(**report,warning_from_freeze=warnings(xs) if len(xs)>1 else None)
    if len(paths[0])>1:
        mix = [(x+y)/2 for x,y in zip(*paths)]
        out['half_each_return_pct'] = 100*(mix[-1]-1)
        out['half_each_dd_pct'] = 100*max(1-v/peak for v,peak in zip(mix,accumulate(mix,max)))
    else:
        out.update(half_each_return_pct=None,half_each_dd_pct=None)
    return out


if __name__=='__main__':
    print(json.dumps(compare(*sys.argv[1:]),indent=2,allow_nan=False))
