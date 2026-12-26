"""M19.203/205. Run python controls205.py to build /tmp/controls205.json."""
from collections import defaultdict
import csv
import json
import math
from pathlib import Path
import phases185
import study180
import study195
from history import guard
from weeks import summarize


def book(algo,sat,changes,bp,rotation,half=False):
    """Scale money by two to emulate a 500 USDT account on the 1000 ledger."""
    factor=2 if half else 1
    inputs=[(*r[:4],factor*r[4],*r[5:]) for r in algo]
    features=defaultdict(lambda:dict(b=False,v=False,sigma=defaultdict(float)))
    realized,journal,n,conflicts=study180.ledger(dict(algo=inputs,long=sat),changes,bp,
        'algo_long' if rotation else 'algo',features,False)
    rows=[(ts,pnl/factor) for ts,pnl in realized]
    if half:
        verify(algo,sat,changes,bp,rotation,journal)
    return rows,n,conflicts


def verify(algo,sat,changes,bp,rotation,journal):
    sources={'algo':{r[0]:r for r in algo},'long':{r[0]:r for r in sat}}
    for j in journal:
        entry=j['entry']
        row=sources[j['sleeve']][entry]
        ret=row[2 if bp==7 else 3] if j['exit']==row[1] else changes[entry][1]
        size=j['size']/2
        if not math.isclose(size*ret,j['pnl']/2,abs_tol=1e-10):
            raise ValueError('half-account pnl')
        if j['sleeve']=='algo':
            lots=size/(10*row[4])
            if not math.isclose(lots,round(lots),abs_tol=1e-8):
                raise ValueError('half-account lots')
        if size*(1+bp/10000)>(250 if rotation else 500)+1e-7:
            raise ValueError('half-account budget')


def reconcile(book,ref):
    rows,n,conflicts=book
    s=summarize(rows,())
    metrics=dict(n=n,conflicts=conflicts,net=s['total'],ex5=s['own'],dd_pct=s['dd_pct'])
    for k,val in metrics.items():
        if val is None and not ref[k]:
            continue
        if val is None or round(val,6)!=float(ref[k]):
            raise ValueError(('M19.195 mismatch',k,val,ref[k]))


def controls(root):
    guard()
    with Path(__file__).with_name('scores195.csv').open() as f:
        refs={(r['venue'],r['period'],int(r['bp']),r['mode']):r for r in csv.DictReader(f)
              if r['mode'] in ('algo','183')}
    slow,fast=phases185.build(root)
    for key,algo,changes,_,sat,_,_ in study195.runs(root,slow,fast):
        ident=key['venue'],key['period'],key['bp']
        books=[]
        for half in (False,True):
            for mode in ('algo','183'):
                result=book(algo,sat,changes,key['bp'],mode=='183',half)
                if not half:
                    reconcile(result,refs.pop((*ident,mode)))
                books.append(result[0])
        yield (*ident,*books)
    if refs:
        raise ValueError('missing references')


if __name__=='__main__':
    data=list(controls(Path('/tmp')))
    with Path('/tmp/controls205.json').open('w') as f:
        json.dump(data,f,allow_nan=False)
    print(len(data))
