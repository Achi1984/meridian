"""TS48-compatible offline forward ledger. Only reconciled weekly net returns."""
import argparse
import csv
from datetime import datetime,timezone,timedelta
from hashlib import sha256
import json
from pathlib import Path
import numpy as np
from study100 import MODELS,metrics,size

PIN='0530aeaad859ae3c219e273d9541d68688958142'
START=datetime(2027,1,5,tzinfo=timezone.utc)
WEEK=timedelta(days=7)
HEADER=['entry','rules',*MODELS]


def digest(rows):
    return sha256(json.dumps([PIN,rows],separators=(',',':'),allow_nan=False).encode()).hexdigest()


def evaluate(source,asof,previous=None):
    if asof.tzinfo is None or asof.utcoffset()!=timedelta(0):
        raise ValueError('UTC cutoff required')
    expected=max(0,(asof-START)//WEEK)
    table=csv.DictReader(source)
    if table.fieldnames!=HEADER:
        raise ValueError('schema')
    rows=[]
    for i,x in enumerate(table):
        if (None in x or x['rules']!=PIN or
            x['entry']!=(START+WEEK*i).strftime('%Y-%m-%dT00:00:00Z')):
            raise ValueError('rules, order or calendar')
        v=[float(x[m]) for m in MODELS]
        if not np.isfinite(v).all() or min(v)<=-1:
            raise ValueError('invalid returns')
        rows.append(v)
    if len(rows)!=expected:
        raise ValueError('missing or unfinished weeks')
    if previous is not None:
        n=previous['weeks']
        if (not isinstance(n,int) or not 0<=n<=len(rows) or previous['rules']!=PIN
                or digest(rows[:n])!=previous['digest']):
            raise ValueError('revised or truncated history')
    result=dict(rules=PIN,asof=asof.isoformat(),weeks=len(rows),digest=digest(rows),
                first_close=(START+WEEK).isoformat(),joint=None,kelly=None,
                residual_usd=None,raw_usd=None,simulation_only=True)
    if rows:
        a,b=np.asarray(rows).T
        result.update(joint=metrics(a,b),residual_usd=1000*np.prod(1+a),raw_usd=1000*np.prod(1+b))
        if len(rows)>=32:
            result['kelly']={m:size(x) for m,x in zip(MODELS,[a,b])}
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('csv',type=Path)
    p.add_argument('--asof',required=True,type=datetime.fromisoformat)
    p.add_argument('--previous',type=Path)
    args=p.parse_args()
    prior=json.loads(args.previous.read_text()) if args.previous else None
    with args.csv.open() as f:
        print(json.dumps(evaluate(f,args.asof,prior),allow_nan=False,indent=2))
