"""Optional extraction from pinned Actions archives in batch/ and coverage.zip."""
from pathlib import Path
import hashlib,json,zipfile

def extract():
    records={}
    with open('sources26.json') as f:
        hashes=json.load(f)
    for name,pin in hashes.items():
        p=Path(name)
        if hashlib.sha256(p.read_bytes()).hexdigest()!=pin:
            raise ValueError(name)
        with zipfile.ZipFile(p) as z:
            if name=='coverage.zip':
                a=json.loads(z.read('audit.json'))
                snap={k:a[k] for k in ['begin','end','pins','verified_return','actual_fills']}
                snap['coverage']={k:x['coverage']['ALGO-120'] for k,x in a['portfolio'].items()}
                snap['exits']=[x for x in a['exits'] if x['arm']=='ALGO-120']
                Path('coverage26.json').write_text(json.dumps(snap,indent=2)+'\n')
                continue
            for line in z.open('samples.jsonl'):
                r=json.loads(line)
                b=r['obs']['ALGO:book']
                v=[b['request'],r['source'],b['asof'],b['received'],b['asks']['levels'],b['bids']['levels']]
                records.setdefault(r['ms'],[]).append(v)
    with open('minutes26.jsonl','w') as f:
        for t,vs in sorted(records.items()):
            v=min(vs,key=lambda x:x[:2])
            print(json.dumps([t,len(vs),*v],separators=(',',':')),file=f)

if __name__=='__main__':
    extract()
