"""ECO146–148. No network. Reconcile fixed operational records only."""
import sys,json,csv,hashlib
from pathlib import Path
from decimal import Decimal as D
from collections import defaultdict
root=Path(__file__).resolve().parents[1]
sys.path.append(str(root/'eco136-140'))
sys.path.insert(0,str(root/'end140'))
from receipt import read,verify,need
from recheck import derive,local
def equal(a,b):
    need(abs(D(a)-D(b))<D('1e-8'),'discrepancy')
def details():
    positions,closed=derive()
    out=[]
    for (a,c,t),(end,amount) in sorted(positions.items()):
        if end is None:continue
        paths=[root/p/a for p in ['raw80','raw130','raw135/new']]
        if a=='v12-maker108':paths.append(root/'raw85/events')
        matches=[]
        for base in paths:
            for file in base.glob('*.json'):
                for r in read(file):
                    if r['action']!='exit':continue
                    p=r.get('position',r)
                    if p['at']==t and r.get('coin',c)==c:matches.append((p,r,file))
        need(len(matches)==1,'journal')
        p,r,file=matches[0]
        fees=r['cost'] if 'cost' in r else p['entry_fee']+r['exit_fee']
        net=closed[c,t][a]
        gross=net+fees+p['funding']
        out.append(dict(account=a,coin=c,cluster=f'{c}@{t}',entry=t,end=end,day=local(end)[:10],
                   gross=gross,fees=fees,funding=p['funding'],net=net,source=str(file.relative_to(root))))
    return out
def group(rows,key):
    bins=defaultdict(list)
    for r in rows:bins[r[key] if key else 'all'].append(r)
    if key=='account':
        for f in (root/'raw135/acct').glob('v12-*.json'):bins.setdefault(f.stem,[])
    result={}
    for name,items in bins.items():
        stats={k:sum(r[k] for r in items) for k in ('gross','fees','funding','net')}
        stats.update(exits=len(items),loss_only=sum(min(0,r['net']) for r in items),
                     flipped=sum(r['gross']>0>r['net'] for r in items),losses=sum(r['net']<0 for r in items))
        result[name]=stats
    return dict(sorted(result.items(),key=lambda x:(x[1]['net'],x[0])))
def audit(rows):
    need(hashlib.sha256((root/'raw105/freeze-183/freeze.json').read_bytes()).hexdigest()=='839b9264ba5d11698433c5faf2b667fe0f015256952c5dddc0fb204315aa4dde','freeze')
    check=read('verify150/result.json')
    summary={}
    for k in ('coin','account','cluster',None):
        g=group(rows,k)
        name=k+'s' if k else 'totals'
        ref=check[name] if k else {'all':check[name]}
        need(g.keys()==ref.keys(),name)
        for label,s in g.items():
            for col,val in s.items():equal(val,ref[label][col])
        summary[name]=g if k else g['all']
    multi=[r for r in rows if summary['clusters'][r['cluster']]['exits']>1]
    summary['shared']=group(multi,None)['all']
    summary['single']=group([r for r in rows if r not in multi],None)['all']
    summary['days']=group(rows,'day')
    old,new=read('raw145/algo.json'),read('raw150/algo.json')
    status=verify(old,new,read('raw150/delta.json'))
    algo=sorted([r for r in rows if r['account']=='v12-algo-240'],key=lambda r:r['entry'])
    equal(sum(r['net'] for r in algo),old['net'])
    books=read('verify130/books.json')
    need(len(books)==len(algo)==4,'coverage')
    cases=[]
    for i,(r,b) in enumerate(zip(algo,books),1):
        need(i==b['n'] and r['entry']<=b['entry_ms']<r['end']<=b['exit_ms']<1798758000000,'pair')
        entry,exit=D(b['entry']),D(b['exit'])
        equal((exit+entry)*D('.0007'),b['fees'])
        net=exit-entry-D(b['fees'])-D(b['funding'])
        equal(net,b['net'])
        ok=entry*D('1.0007')<=old['initial']
        need(ok==b['within'],'budget')
        cases.append(dict(n=i,paper=r['net'],replay=net if ok else None,entry_with_fee=entry*D('1.0007')))
    valid=[r for r in cases if r['replay'] is not None]
    summary['algo']=dict(asof=local(new['observed_until']),exit=status,closed=new['closed'],realized=new['net'],
        marked=new['equity']-new['initial'],cases=cases,paired_paper=sum(r['paper'] for r in valid),
        paired_replay=sum(r['replay'] for r in valid),execution_verified=False,full_replay=None)
    summary['release']=False
    return summary
if __name__=='__main__':
    rows=details()
    x=audit(rows)
    if '--csv' in sys.argv:
        w=csv.DictWriter(sys.stdout,fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    else:print(json.dumps(x,default=str,indent=2))
