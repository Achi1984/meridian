"""Read-only QT01 journal check with an externally retained baseline digest."""
import argparse
from hashlib import sha256
import json
from trader import forward
from forward20 import read, MODELS


def bind(left,right,expected=None):
    a,ca,ea=read(left,MODELS[0])
    b,cb,eb=read(right,MODELS[1])
    if ca!=cb or a['cost']!=b['cost'] or a['freeze']!=b['freeze']:
        raise ValueError('misaligned inputs')
    day=a['freeze']
    summaries=[forward(events,day) for events in (ea,eb)]
    past=[[cfg,[e for e in events if e['date']<=day]] for cfg,events in [(a,ea),(b,eb)]]
    digest=sha256(json.dumps(past,sort_keys=True,allow_nan=False).encode()).hexdigest()
    if expected is None:
        if summaries[0]['sessions']:
            raise ValueError('cannot register retrospectively')
        return dict(freeze=day,cost=a['cost'],digest=digest)
    if expected!=digest:
        raise ValueError('baseline changed')
    if not summaries[0]['sessions']:
        raise ValueError('no post-freeze sessions')
    return dict(freeze=day,cost=a['cost'],through=ea[-1]['date'],digest=digest,
                models=dict(zip(MODELS,summaries)),simulation_only=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('re134')
    p.add_argument('re81')
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument('--register',action='store_true')
    mode.add_argument('--verify',metavar='PREVIOUS_DIGEST')
    args=p.parse_args()
    print(json.dumps(bind(args.re134,args.re81,args.verify),indent=2,allow_nan=False))
