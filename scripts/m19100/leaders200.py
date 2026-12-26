"""Frozen comparison, not a ranking. python leaders200.py [CSV directory]."""
import csv
import math
from pathlib import Path
import sys
from history import guard
from portfolio120 import write

OLD=('algo','long','algo_long','combined','181','183','184')
REFS=('algo','algo_long','183')
MODES=OLD+('193','194','195','196','197','198','199')
LATE=tuple((v,p) for v in ('Binance','OKX') for p in ('2024-26','2024-25','2026'))
WINDOWS=(('early','2022-23'),)+LATE
FIELDS=('n','conflicts','net','ex5','dd_pct')


def matrix(root):
    guard()
    data={}
    for name,modes,windows in [('early185',OLD,WINDOWS[:1]),('scores190',OLD,LATE),
                               ('scores195',REFS+MODES[7:10],WINDOWS),
                               ('scores200',MODES[10:],WINDOWS)]:
        required={(m,v,p,str(bp)) for m in modes for v,p in windows for bp in (7,14)}
        seen=set()
        with (Path(root)/(name+'.csv')).open(newline='') as f:
            for r in csv.DictReader(f):
                v,p,m,bp=r.get('venue','early'),r['period'],r['mode'],r['bp']
                if (v,p) not in windows or r.get('limited','False')!='False':
                    continue
                key=m,v,p,bp
                if key not in required and not (name=='scores200' and m in REFS):
                    raise ValueError(('unexpected run',name,key))
                if key in seen:
                    raise ValueError(('duplicate',name,key))
                seen.add(key)
                out={k:r[k] for k in FIELDS}
                for ref in REFS:
                    if ref=='183' and name in ('early185','scores190'):
                        continue
                    flag=r['pass_'+ref]
                    if flag not in ('True','False'):
                        raise ValueError(('invalid gate',key))
                    out['pass_'+ref]=flag
                    out['ex_'+ref]=r[('ex5_' if name in ('early185','scores190') else 'ex_')+ref]
                for k,val in out.items():
                    if not k.startswith('pass_') and not (k=='ex5' and val=='') and not math.isfinite(float(val)):
                        raise ValueError(('invalid metric',key,k))
                prev=data.setdefault(key,{})
                if any(prev[k]!=out[k] for k in prev.keys()&out.keys()):
                    raise ValueError(('conflicting controls',name,key))
                prev.update(out)
        if required-seen:
            raise ValueError(('missing runs',name,sorted(required-seen)))
    result=[]
    for mode in MODES:
        for venue,period in WINDOWS:
            for bp in ('7','14'):
                row=data[mode,venue,period,bp]
                record=dict(mode=mode,venue=venue,period=period,bp=bp,
                            **{k:row[k] for k in FIELDS})
                for ref in REFS:
                    record['ex_'+ref]=row.get('ex_'+ref)
                    record['pass_'+ref]=row.get('pass_'+ref)
                result.append(record)
    return result


def run(root=Path('.')):
    rows=matrix(root)
    write(Path(root)/'leaders200.csv',rows)
    return rows


if __name__=='__main__':
    run(Path(sys.argv[1]) if len(sys.argv)>1 else Path('.'))
