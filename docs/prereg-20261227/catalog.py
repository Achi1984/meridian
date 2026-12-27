"""Reconcile descriptions without publishing issue or comment text. No strategy imports."""
import hashlib, csv, json, re, sys
from pathlib import Path
from collections import defaultdict
HERE=Path(__file__).parent
def sha(x):
    return hashlib.sha256((x or '').encode()).hexdigest()

def compile_index(folder,index):
    rows={}
    for pattern in ('oldmer*.json','mermap_*.json'):
        for p in folder.glob(pattern):
            for n,title,body,created,updated in json.loads(p.read_bytes()):
                v=(title,body,created,updated)
                if n in rows and rows[n]!=v: raise ValueError(n)
                rows[n]=v
    with index.open() as f:
        ids={int(x['number']):x for x in csv.DictReader(f)}
    if set(rows)!=set(ids) or len(rows)!=3024:raise ValueError('incomplete')
    parts=defaultdict(lambda:{'issues':set(),'pull':set()})
    with open(HERE/'catalog.csv','w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['number','kind','body_sha256','body_chars','updated_utc','review_hints'])
        for n in sorted(rows):
            title,body,created,updated=rows[n]
            r=ids[n]
            if sha(title)!=r['title_sha256'] or created!=r['created_utc']:raise ValueError(n)
            hints=[k for k,p in [('funding',r'funding|carry'),('simulation',r'paper|demo|simulat'),
              ('test',r'backtest|holdout|out.of.sample|stresstest|out.of.time'),
              ('strategy',r'trend|momentum|listing|reversal|maker|macd|breakout|arbitrage|rotation|squeeze|lead.lag'),
              ('evidence',r'preregist|vorabplan|frozen|evidence|trials?\.csv')] if re.search(p,title+' '+(body or ''),re.I)]
            w.writerow([n,r['kind'],sha(body),len(body or ''),updated,' '.join(hints) or 'unclassified'])
            for lo,hi in re.findall(r'\bV12\.(\d{1,3})(?:[–-](?:V12\.)?(\d{1,3}))?',title,re.I):
                for i in range(int(lo),int(hi or lo)+1):
                    parts[i][r['kind']].add(n)
    with open(HERE/'v12.csv','w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['scope','issue_mentions','pr_mentions','use'])
        for i,tags in sorted(parts.items()):
            w.writerow([f'V12.{i}',*[' '.join(map(str,sorted(tags[k]))) for k in ('issues','pull')],'document_only'])

if __name__=='__main__':compile_index(*map(Path,sys.argv[1:]))
