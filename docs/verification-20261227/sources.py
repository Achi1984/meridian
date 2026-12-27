"""Reconcile local GitHub search captures with the pinned inventory. No trading data."""
import csv, json, hashlib, re, sys
from pathlib import Path

def build(index, files, dest):
    with open(index) as f:
        baseline={int(r['number']):r for r in csv.DictReader(f)}
    records={}
    for file in files:
        for n,row in json.loads(file.read_text()).items():
            if int(n) in records and records[int(n)]!=row:
                raise ValueError('conflict '+n)
            records[int(n)]=row
    if set(records)!=set(baseline) or len(baseline)!=3024:
        raise ValueError('inventory mismatch')
    with open(dest,'w') as f:
        out=csv.writer(f,lineterminator='\n')
        out.writerow(['number','kind','state','title_match','title_ids','body_refs_sample','scope'])
        for n in range(1,3030):
            if n not in records:
                out.writerow([n,'unknown','unknown','','','','missing'])
                continue
            title,state,refs=records[n]
            r=baseline[n]
            match=hashlib.sha256(title.encode()).hexdigest()==r['title_sha256']
            tags=re.findall(r'(?<![A-Z0-9])(?:M|RE|GB|MA|MQ|MR|LS|WS|V)\d+(?:\.\d+)?(?:[–-]\d+(?:\.\d+)?)?',title.upper())
            refs=list(dict.fromkeys(x[1:] for x in refs if re.fullmatch(r'#\d{1,4}',x)))
            out.writerow([n,r['kind'],state,int(match),' '.join(tags),' '.join(refs),
                          'document_only' if n in (3019,3024,3029) else 'unclassified'])
if __name__=='__main__':
    build(sys.argv[1],sorted(Path(sys.argv[2]).glob('merrefs*.json')),sys.argv[3])
