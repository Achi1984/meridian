"""Reconcile against frozen SA11–18. Never select a winning parameter."""
import csv
import gzip
import hashlib
from collections import defaultdict
from datetime import date
from pathlib import Path
from trader import replay, summary


def cases():
    path=Path('daily.csv.gz')
    if hashlib.sha256(path.read_bytes()).hexdigest()!='2477a3cfa5f58cb9128e526746448cf2d659a8573cf24ec72157a0d06020b028':
        raise ValueError('changed TS61 data')
    groups=defaultdict(list)
    with gzip.open(path,'rt') as f:
        for x in csv.DictReader(f):
            for m in ['RE134','RE81']:
                groups[x['era'],x['cost'],x['lag'],m].append((date.fromisoformat(x['date']),float(x[m])))
    for key,bars in sorted(groups.items()):
        yield key,replay([d for d,_ in bars],bars,key[1],True)


def check():
    with open('re_result.csv') as f:
        ref={(x['era'],x['cost'],x['lag'],x['model']):x for x in csv.DictReader(f) if x['model']!='mix'}
    out=[]
    for key,events in cases():
        src=ref.pop(key)
        s=summary(events)
        for field,col in [('equity','end_usd'),('fees','overlay_cost_usd'),('cagr_pct','cagr_pct'),
                          ('max_dd_pct','dd_pct'),('annual_vol_pct','vol_pct')]:
            if abs(s[field]-float(src[col]))>1e-7:
                raise ValueError((key,field,s[field],src[col]))
        if any(s[k]!=src[k] for k in ('start','end')):
            raise ValueError('date mismatch')
        out.append(dict(zip(['era','cost','lag','model'],key),
                        **{k:round(v,8) if isinstance(v,float) else v for k,v in s.items()
                           if k not in ('units','cash','next_session','next_weight')}))
    if ref or len(out)!=16:
        raise ValueError('missing scenarios')
    with open('benchmark.csv','w') as f:
        writer=csv.DictWriter(f,out[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(out)


if __name__=='__main__':
    check()
