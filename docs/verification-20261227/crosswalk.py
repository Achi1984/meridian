"""Publication scope only. A title range is NOT evidence that any test ran."""
import re,csv
from collections import defaultdict
from pathlib import Path
here=Path(__file__).parent

def scopes(tags):
    for tag in tags.split():
        match=re.fullmatch(r'(M(?:1[3-9]|2[0-3])\.|RE|GB|MQ|MR|LS|WS|MA)(\d{1,3})(?:[–-](\d{1,3}))?',tag)
        if match:
            name,low,high=match.groups()
            for i in range(int(low),int(high or low)+1):
                yield name+f'{i:02}'

def write():
    refs=defaultdict(lambda: {'issues':set(),'pull':set()})
    with open(here/'links.csv') as f:
        for x in csv.DictReader(f):
            for tag in scopes(x['title_ids']):
                refs[tag][x['kind']].add(int(x['number']))
    with open(here/'scopes.csv','w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['scope','issue_refs','pr_refs','plan_status','use'])
        for tag,d in sorted(refs.items()):
            w.writerow([tag,*(' '.join(map(str,sorted(d[k]))) for k in ('issues','pull')),
                        {0:'unknown',1:'check_source'}.get(len(d['issues']),'ambiguous'),'document_only'])
if __name__=='__main__':
    write()
