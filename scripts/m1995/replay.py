"""Synthetic replay. Database calls are replaced in memory."""
import paper,main,json,sys
pending="--missing-funding" in sys.argv
from audit import *
from capture import capture
t=START
st=paper.start(t-1)
rows=[]
for k in range(0,496,15):
    now=t+k*M+(301000 if k==0 else 62000)
    bid=.10+k*.00001
    s=dict(t=t+k*M,now=now,quote_ms=now-120,signal=k==0,spot=.4,perp=.6,errors=[],
      bid=bid,ask=bid+.00001,asks=[(bid+.00001,120),(bid+.00002,15000)],
      bids=[(bid,120),(bid-.00001,15000)],ct_val=10,spread_bps=1,
      oi={t-5*M:100,t+235*M:120},funding={} if pending else {t+240*M:.0001},
      closes={t+j*M:.1+j*.00001 for j in range(0,k+1,15)})
    st=paper.tick(st,s)
    r=dict(ledger='x'+chr(96)*3+'json\n'+json.dumps(st)+'\n'+chr(96)*3,active=True,version=k)
    def sql(q,*args):
        if 'select active' in q:return [r]
        if 'SELECT slot' in q:return [dict(slot=x['slot'],status=x['status'],sample=json.dumps({a:b for a,b in x['sample'].items() if a not in ['analysis','accounts']})) for x in rows]
        assert 'INSERT INTO public.algo_observations' in q
        sample=json.loads(args[-1])
        assert 'analysis' in sample,sample
        rows.append(dict(slot=int(args[0]),status=args[2],sample=sample))
        return [1]
    main.sql=sql
    main.clock=lambda:t+(k+7)*M+2000
    main.observe(t+(k+7)*M)
r=rows[-1]['sample']['analysis']
if pending:
    assert r['paired']==0 and all(a['position']['warning']=='funding pending' for a in st['accounts'].values())
    assert all(a['rank'] is None for a in r['accounts'].values())
    print('PASS missing funding')
    sys.exit(0)
assert r['paired']==1 and len(r['paired_bid_marks'])==1 and not r['missing_observer']
for n in NAMES:
    a=r['accounts'][n];c=a['costs'][0]
    assert c['entry'] and c['exit']
    print(n,a['rank'],a['cash'],c['fees'],c['funding'])
