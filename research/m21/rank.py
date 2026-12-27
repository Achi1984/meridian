"""M21 historical league tables. The pinned development windows end in November 2026."""
from collections import defaultdict
import csv
from hashlib import sha256
from io import StringIO
import math
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parent.parent
KEYS=(('early',7),('early',14),('OKX',7),('OKX',14))
PINS={
    'm20181/final196.csv': '69c241be1a32158105ef0508139287a27c73130fa6a2467d5c525db6ab24c615',
    'm20141/scores.csv': 'd76673896a4384cc279d2a2dd33a7b08e09fe619d5892ad21727f915e108e297',
    'm20121/outcomes.csv': '7277fbf494b536d5c056975c452ea231da798398ec838a17178d05a1e6c9123f',
    'm2061/comparison.csv': 'd413e348a74b0228eabc80f7efbb7e0d896f910dbab2d9c01bfe232e01b7d50b',
    'm20101/scenarios.csv': '4a7a8aeb2d982a7660182bbd5664c0bf30c8d073c3013382a608eb2635fab3f5',
    'm20161/capital171.csv': '978f4a72e57b51cc2c74b89176916994dce0793549ed83e243c6d284f8327eea',
    'm2081/gates.csv': '30843f705a43c798fda64b57714d14f07bda6829aa632dbbaeed6e498159e51c',
    'm20121/short136.csv': '58013da6ac013527445f27712ee9f6ae579f5f60eccba0e156fc52a226d8bd9f',
    'm20next/results.csv': '6fea659c330b4de0dcf359f0cca499156c64c5d24a981786f808be75c4dad1e5',
    'm20next/risk51dyn.csv': '7eb3cb8b6aa9150cee7f83bcf0d7a46a3c967a0d252c6cdb860cc500f6724141',
    're141150/combined.csv': 'eff288b88aaa8096adc8581e74f418eed159bd95c484767cfd8dff6a6c02d451',
}
RE='re141150/combined.csv'
FIELDS='group rank model currency cases min_calmar min_cagr_pct min_net max_dd_pct min_without5weeks max_missing early_7 early_14 late_7 late_14 source'.split()


def read(name,external=None):
    data=(external if external else ROOT/name).read_bytes()
    if sha256(data).hexdigest()!=PINS[name]:
        raise ValueError('unrecognized source '+name)
    return list(csv.DictReader(StringIO(data.decode())))


def numeric(value):
    x=float(value)
    if not math.isfinite(x):
        raise ValueError('nonfinite')
    return x


def rank(rows,field):
    rows=sorted(rows,key=lambda x:(-numeric(x[field]),x['model']))
    if len({x['model'] for x in rows})!=len(rows):
        raise ValueError('duplicate model')
    return [dict(row,rank=i) for i,row in enumerate(rows,1)]


def name_of(path,r):
    if path=='m20121/outcomes.csv':
        b,m=r['base'],r['model']
        if m=='hold':
            return b
        if m=='static':
            return 'exit' if b=='fixed' else 'defensive_exit'
        return b+'_'+m
    if path=='m20161/capital171.csv':
        return 'cash' if r['algo_cap']=='500' else 'cash_40_60'
    if path=='m20121/short136.csv':
        return {'cash':'defensive_80_cash','short':'defensive_80_short','defensive':'defensive'}[r['allocation']]
    if path=='m2081/gates.csv' and r['model']=='cash':
        return 'single_algo_cash'
    return r['model']


def cases(values):
    if set(values)!=set(KEYS):
        raise ValueError('incomplete windows')
    net,dd,stress,missing=zip(*(values[k] for k in KEYS))
    return dict(cases=4,min_net=min(net),max_dd_pct=max(dd),min_without5weeks=min(stress),
                max_missing=max(missing),**dict(zip(FIELDS[11:15],net)))


def historical(path):
    re_rows=[]
    for r in read(RE,path):
        if int(r['cases'])!=8:
            raise ValueError('RE coverage')
        re_rows.append(dict(group='RE',model=r['model'],currency='USD',cases=8,
            min_calmar=numeric(r['min_calmar']),min_cagr_pct=numeric(r['min_cagr']),
            max_dd_pct=numeric(r['max_dd']),min_without5weeks=numeric(r['min_no5']),source=RE))
    yield from rank(re_rows,'min_calmar')
    history=defaultdict(dict)
    sources={}
    dyn='m20next/risk51dyn.csv'
    marks={(x['era'],x['bp']):x for x in read(dyn)}
    for f in PINS:
        if f in (RE,dyn):
            continue
        for r in read(f):
            if r.get('scope','pair')!='pair':
                continue
            if float(r.get('capital',r.get('initial',1000)))!=1000:
                raise ValueError('wrong capital')
            model=name_of(f,r)
            key=r['era'],int(r['bp'])
            if f=='m20next/results.csv':
                if model=='fixed':
                    continue
                m=marks[r['era'],r['bp']]
                if numeric(r['net'])!=numeric(m['net']):
                    raise ValueError('dynamic mismatch')
                r.update(dd15_pct=m['mtm15_dd_pct'],missing=m['missing_intervals'])
            value=(numeric(r['net']),numeric(r.get('dd15_pct',r.get('dd_pct'))),
                   numeric(r.get('without5weeks',r.get('ex5'))),int(r.get('missing',r.get('missing_marks'))))
            old=history[model].get(key)
            if old is not None:
                if any(abs(a-b)>1e-6 for a,b in zip(value,old)):
                    raise ValueError((model,key,old,value))
                continue
            history[model][key]=value
            sources[model]=f if model!='dyn' else f+' + '+dyn
    yield from rank([dict(group='M20',model=m,currency='USDT',source=sources[m],**cases(v))
                     for m,v in history.items()],'min_net')


if __name__=='__main__':
    result=list(historical(Path(sys.argv[1])))
    out=csv.DictWriter(sys.stdout,FIELDS,lineterminator='\n')
    out.writeheader()
    out.writerows(result)
