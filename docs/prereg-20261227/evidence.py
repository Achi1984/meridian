"""Reconstruct the detailed publication index without running any strategy."""
import csv, hashlib, io, json, sys
from pathlib import Path
from decimal import Decimal
from collections import Counter

COMMIT = 'a4514795556c46d5a099ffcf7d42b8da20b4a4df'
BASE = 'https://github.com/Achi1984/meridian/blob/' + COMMIT + '/scripts/'
M13 = {'guard50':2372,'half':2369,'neighbors':2355,'risk':2346,'seven':2366,
       'validation':2359,**{'ok'+str(i):2378+(i-60)//5*3 for i in range(60,101,5)}}
M14 = {'m14':2405, **{'m14'+str(i):2411+(i-15)//5*3 for i in range(15,101,5)}}
M15 = {'m15'+str(i).zfill(2):2465+(i-5)//5*3 for i in range(5,81,5)}
ISSUES = {**M14,**M15,'m1590':2513,'m1591':2517,'m1594':2520,'m1601':2522}
CONTEXT = 'family block scenario depth_weight venue period market universe size group basket sample year scope side age slip omit omit2025'.split()
KEYS = 'id case name strategy rule mode model series'.split()
CHECKS = 'passes approved statistical_pass pass_all candidate eligible_research'.split()


def require(value, message):
    if not value:
        raise ValueError(message)


def issue(path, row):
    first,second,*_ = path.split('/')
    if first!='m13':
        return ISSUES[first]
    return int(row['issue']) if second=='registry' else M13[second]


def sign(value):
    if not value:
        return 'unknown'
    x = Decimal(value)
    require(x.is_finite(),'non-finite')
    return 'negative' if x<0 else 'positive' if x>0 else 'zero'


def tags(row, fields):
    return '|'.join(k+'='+row[k] for k in fields if row.get(k))


def table(path, raw, expected, seen, plans):
    require(hashlib.sha256(raw).hexdigest()==expected,'table hash')
    rows=csv.DictReader(io.StringIO(raw.decode('utf8')))
    for i,r in enumerate(rows,1):
        key=path+'#'+str(i)
        payload=json.dumps(r,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()
        digest=hashlib.sha256(payload).hexdigest()
        copy=seen.setdefault(digest,key)
        n=issue(path,r)
        require(n in plans,'unknown issue')
        field='net' if 'net' in r else 'account_pct' if 'account_pct' in r else 'none'
        value=r.get(field,'')
        unit={'net':'USDT_plan','account_pct':'pct','none':'unknown'}[field]
        rule=tags(r,KEYS)
        if not rule:
            rule=tags(r,['group','side','age'])
        require(rule,key)
        detail=dict(source=key,issue=n,rule=rule,context=tags(r,CONTEXT),
                    bp=r.get('bp',r.get('bps','')),n=r.get('n',''),trades=r.get('trades',''),
                    metric=field,unit=unit,value=value,sign=sign(value),double=r.get('double',''),
                    stress=r.get('stress',''),source_flags=tags(r,CHECKS),alias_of=r.get('original',''),
                    exact_copy_of=copy if key!=copy else '',approval='blocked')
        yield detail, digest


def dump(path,rows):
    with path.open('w',newline='',encoding='utf8') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def build(src,gate,index,out):
    expected=(gate/'register_sources.sha256').read_bytes()
    require(hashlib.sha256(expected).hexdigest()=='a7ef6edfcbb76e8bd3309a04af23c5416089404d04eb703bf955858a13524a30','pins')
    with index.open() as f:
        plans={int(r['number']):r['created_utc'] for r in csv.DictReader(f) if r['kind']=='issues'}
    with (gate/'records.csv').open() as f:
        previous=list(csv.DictReader(f))
    seen,details,refs,hashes={},[],[],[]
    for line in expected.decode().splitlines():
        sha,name=line.split()
        if name in ('ma_audit/trials.csv','m17/research2531/trials.csv'):
            continue
        block=[]
        for item,record_hash in table(name,(src/name).read_bytes(),sha,seen,plans):
            block.append(item)
            hashes.append(dict(source=item['source'],record_sha256=record_hash,copy_of=item['exact_copy_of']))
        details.extend(block)
        for n in sorted({item['issue'] for item in block}):
            group=[d for d in block if d['issue']==n]
            refs.append(dict(path=name,issue=n,created_utc=plans[n],rows=len(group),
                             mapping='plan_scope' if name=='m1490/results.csv' else 'readme_issue',
                             doc=BASE+name.rsplit('/',1)[0]+'/README.md',
                             negative=sum(d['sign']=='negative' for d in group),
                             source=BASE+name,plan='https://github.com/Achi1984/meridian/issues/'+str(n)))
    require(hashes==previous and len(details)==1952,'prior index mismatch')
    originals={x['rule'][3:] for x in details if x['source'].startswith('m13/registry/registry.csv#')}
    require(all(x['alias_of'] in originals for x in details if x['alias_of']),'unknown alias')
    out.mkdir(exist_ok=True,parents=True)
    dump(out/'evidence.csv',details)
    dump(out/'evidence_sources.csv',refs)
    print(Counter((r['metric'],r['sign']) for r in details))
    print(len({r['issue'] for r in details}),'issues',len(refs),'references')


if __name__=='__main__':
    build(*map(Path,sys.argv[1:]))
