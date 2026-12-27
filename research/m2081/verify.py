"""Reconcile both independent references without changing selection."""
from pathlib import Path
import math,csv,sys
import copilot96,claude82
from trades81 import stats
from features91 import PEERS


def check(work):
    with (work/'features.csv').open() as f:
        data=list(csv.DictReader(f))
    seen={}
    for x in data:
        if x['leg']!='long':
            continue
        def value(k):
            return float(x[k]) if x[k] else None
        ref=copilot96.allow([value(k) for k in PEERS],value('asset'),value('btc'))
        key=x['era'],x['entry'],x['symbol']
        if ref!=seen.setdefault(key,ref) or str(ref)!=x['passed']:
            raise ValueError('gate mismatch')
    with (work/'overview.csv').open() as f:
        groups=list(csv.DictReader(f))
    for g in groups:
        rows=[float(x['net']) for x in data if x['era']==g['era'] and x['bp']==g['bp']
              and x.get(g['by'],'all')==g['group']]
        ref=claude82.stats(rows)
        if not rows or ref!=stats(rows) or abs(ref[-1]-float(g['net']))>1e-6:
            raise ValueError('stats mismatch')
    print(len(seen),'distinct Long decisions and',len(groups),'groups verified')


if __name__=='__main__':
    check(Path(sys.argv[1]))
