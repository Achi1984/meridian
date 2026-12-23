"""Preserve quotes sufficient to replay both directions without expiring CI artifacts."""
import json
from pathlib import Path


def compact(quote):
    # Keep both sides for comparison, cap only after covering twice the entry notional.
    for side in ('a','b'):
        value=0
        for i,(p,q) in enumerate(quote[side]):
            value+=float(p)*float(q)
            if value>=2000:
                quote[side]=quote[side][:i+1]
                break
    return quote


def freeze():
    extra={}
    if Path('extra.jsonl').exists():
        for line in Path('extra.jsonl').read_text().splitlines():
            r=json.loads(line)
            extra[r['day'],r['coin']]=r
    for path in sorted(Path('.').glob('books*.jsonl')):
        with open(path.name.replace('books','snapshot'),'w') as f:
            for line in path.read_text().splitlines():
                r=json.loads(line)
                new=extra.pop((r['day'],r['coin']),r)
                if new['prefix']!=r['prefix'] or new['start']!=r['start']:
                    raise ValueError('archive mismatch')
                new['quotes']={k:compact(v) for k,v in new['quotes'].items()}
                print(json.dumps(new,separators=(',',':')),file=f)
    if extra:
        raise ValueError('unexpected key')


if __name__=='__main__':
    freeze()
