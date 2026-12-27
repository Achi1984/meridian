"""Offline publication inventory. No strategy calculations. No promotion."""
import csv, hashlib, io, json, sys
from pathlib import Path
from collections import Counter

ROOT=Path(__file__).parent
BASE='a4514795556c46d5a099ffcf7d42b8da20b4a4df'
NEW='70431e0c9dc2d442a33d11421023dfa6403e46aa'
M17='m17/research2531/trials.csv'
M15='ma_audit/trials.csv'
M13='m13/registry/registry.csv'
REP='m13/registry/repeats.csv'
MANIFEST='a7ef6edfcbb76e8bd3309a04af23c5416089404d04eb703bf955858a13524a30'


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(value):
    return hashlib.sha256(value).hexdigest()


def checked(path, expected):
    value=path.read_bytes()
    require(digest(value)==expected,str(path))
    return value.decode('utf8')


def catalog(root):
    manifest=checked(ROOT/'register_sources.sha256',MANIFEST)
    tables={}
    for line in manifest.splitlines():
        sha,name=line.split()
        require(name not in tables,'source repeated')
        rows=list(csv.DictReader(io.StringIO(checked(root/name,sha))))
        require(bool(rows) and all(None not in row and None not in row.values() for row in rows),name)
        tables[name]=rows
    return tables


def inventory(tables):
    seen={}
    for path,rows in tables.items():
        if path in (M15,M17):
            continue
        for line,row in enumerate(rows,1):
            fingerprint=digest(json.dumps(row,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode())
            key=f'{path}#{line}'
            yield key,fingerprint,seen.get(fingerprint,'')
            seen.setdefault(fingerprint,key)


def records(tables,dates):
    result=[]
    def add(source,idx,uid,issue,proof,role,net,decision,rule,market='',sample='',cost='',benchmark='',data='',duplicate=''):
        result.append(dict(id=uid,role=role,issue=issue,issue_utc=dates[issue],evidence=proof,
                           source=source+'#'+str(idx),rule=rule,market=market,sample=sample,cost=cost,
                           benchmark=benchmark,data_sha256=data,net_source_units=net,verdict=decision,
                           duplicate_of=duplicate,approval='blocked'))
    for i,r in enumerate(tables[M13],1):
        add(M13,i,'M13/'+r['id'],int(r['issue']),2365,r['family'],r['net'],
            'local_only' if r['candidate']=='True' else 'not_selected',r['id'],'','through 2026-11-30')
    ids={r['id'] for r in result}
    for i,r in enumerate(tables[REP],1):
        orig='M13/'+r['original']
        require(orig in ids,'dangling duplicate')
        add(REP,i,'M13/alias/'+r['id'],int(r['issue']),2365,'alias',r['net'],'alias',r['id'],duplicate=orig)
    require(len(tables[M15])==len(tables['m1594/results.csv']),'coverage')
    for i,(r,original) in enumerate(zip(tables[M15],tables['m1594/results.csv']),1):
        require(all(r[k]==v for k,v in original.items()),'M15 crosswalk')
        add(M15,i,'M15.94/'+r['case'],int(r['plan']),2525,r['role'],r['net'],r['audit'],
            r['case'],'Bybit USDT','2021-11-15/2025-12-31 listing')
    for i,r in enumerate(tables[M17],1):
        add(M17,i,r['version'],2531,2532,'rule',r['mean_net'],r['verdict'],
            r['condition'],r['market'],r['sample'],r['side_bp']+' bp/side','baseline|hold_net',r['sha256'])
    require(len({r['id'] for r in result})==len(result),'duplicate identifier')
    return result


def build(root,index,out):
    with open(index,encoding='utf8') as f:
        dates={int(r['number']):r['created_utc'] for r in csv.DictReader(f) if r['kind']=='issues'}
    tables=catalog(root)
    rows=records(tables,dates)
    refs=list(inventory(tables))
    require((len(refs),sum(bool(r[2]) for r in refs),len(rows))==(1952,2,138),'scope')
    out.mkdir(parents=True,exist_ok=True)
    with (out/'trials.csv').open('w',encoding='utf8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    with (out/'records.csv').open('w',encoding='utf8',newline='') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(['source','record_sha256','copy_of'])
        writer.writerows(refs)
    print(Counter(r['role'] for r in rows))


if __name__=='__main__':
    build(*map(Path,sys.argv[1:]))
