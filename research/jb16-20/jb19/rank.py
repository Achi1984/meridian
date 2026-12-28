"""Audit positive rows, using sources pinned by M19.95. No network."""
import sys,json,hashlib,csv
from pathlib import Path
if not __debug__:raise SystemExit('assertions required')
root=Path(sys.argv[1])
rank=json.load(open(root/'rank.json'))
def r(i):return json.load(open(root/f'r{i}.json'))
def rows(file,data):
 with open(file,'w') as f:
  w=csv.writer(f);w.writerows(data)
sources=[['index','file','source','sha256']]
for i in [0,1,2,3,4,5,6,9,11,13,14,16,18,19,22]:
 f=root/f'r{i}.json'
 sources.append([i,f.name,rank[i]['Quelle'],hashlib.sha256(f.read_bytes()).hexdigest()])
rows('sources.csv',sources)
out=[['id','name','group','reported','source_value','closed','test','ex_best','ex_two']]
def check(i,n,v,level,profits=None):
 x=rank[i];val=float(x['Ergebnis'].replace(',','.'))
 assert abs(v-val)<0.00000051 and n==int(x['Abschlüsse']),(i,v,val,n)
 minus=['','']
 if profits!=None:
  assert len(profits)==n and abs(sum(profits)-v)<1e-6,(i,sum(profits),v)
  minus=[v-sum(sorted([z for z in profits if z>0],reverse=True)[:k]) for k in (1,2)]
 out.append([i,x['Konto'],x['Gruppe'],val,v,n,level,*minus])
for i in range(4):
 a=r(i);assert a['position']==None and not a['live'] and abs(a['cash']-a['initial']-a['net'])<1e-6
 check(i,a['closed'],a['net'],'cash')
a=next(x for x in r(4)['accounts'] if x['branch']=='mr-paper-mr10')
assert a['realized_net_usdt']==0 and a['open']==1
check(4,0,a['total_net_usdt'],'open only')
a=r(5)['accounts']['baseline']
check(5,a['trades'],a['net'],'ledger',[x['net'] for x in a['ledger']])
for i in range(6,11):
 key=rank[i]['Konto']
 a=(r(6)['matchedAccounts'] if i<9 else r(9)['accounts'])[key]
 p=[x['netUSDT'] for x in r(6)['trades'][key]]
 check(i,a['closed'],a['realizedNetUSDT'],'shared BTC path',p)
assert r(6)['trades']['original']==r(6)['trades']['directional']
assert r(11)['forward']['ledgers']['hybrid']['trades']==r(11)['forward']['ledgers']['shortOnly']['trades']
bars=r(9)['candles']
assert all(b[0]-a[0]==3600000 for a,b in zip(bars,bars[1:]))
assert all(t<1798758000000 and 0<l<=min(o,c)<=max(o,c)<=h for t,o,h,l,c in bars)
B={x[0]:x for x in bars}
btc=[['id','entry_ms','exit_ms','entry_open_slip_ok','exit_in_bar_ex_slip','funding_unknown_hours','entry_info_delay_ms','net']]
for i,a in [(11,r(11)['forward']['ledgers']['hybrid']),(12,r(11)['forward']['ledgers']['shortOnly']),(13,r(13)['books']['exception']),(14,r(14)['bots']['Short']),(15,r(14)['bots']['Short'])]:
 k='fixed' if i==15 else 'compound'
 p=[]
 for x in a['trades']:
  t,u=x['entryBar'],x['exitBar']
  assert t<=u and x.get('side',-1)==-1
  v=x['net'][k];p.append(v)
  b=B[u];px=x['exit']/1.0003
  obs=x.get('entryObservedAt',x.get('entryKnownBy'))
  btc.append([i,t,u,abs(B[t][1]*.9997-x['entry'])<1e-6,b[3]<=px<=b[2],len(x['unverifiedFundingHours']),obs-t if obs else None,v])
 check(i,a[k]['closed'],a[k]['balance']-1000,'BTC ledger',p)
rows('btc.csv',btc)
for i in [16,17]:
 a=r(16)['summary'][rank[i]['Konto']];check(i,a['closed'],a['realizedNet'],'summary')
a=r(18)['accounts']['LS05'];p=[x['net'] for x in a['trades']]
check(18,len(p),a['equity']-1000,'ledger',p)
for i in [19,20,21]:
 p=[float(x['net']) for x in r(19)['paper'] if x['state']=='closed' and x['frame']==rank[i]['Konto']]
 check(i,len(p),sum(p),'paper only',p)
a=r(22)['accounts']['4h'];assert a['position'] and a['cash']<1000
check(22,a['trades'],a['equity']-1000,'open included')
assert len(rank)==24 and rank[23]['Konto']=='Aurum'
out.append([23,'Aurum','Cubrik',rank[23]['Ergebnis'],'',1,'excluded sizing error','',''])
rows('rank_audit.csv',out)
print('23 matched, one excluded')
