"""JB19 offline independent V12.95 panel reconstruction. Run from this folder."""
from pathlib import Path
import pandas as pd,numpy as np,sys,json,zipfile,hashlib
base=Path(sys.argv[1])
def check(p,h):
 if hashlib.sha256(p.read_bytes()).hexdigest()!=h:raise ValueError(p)
check(base/'hist96final/manifest.json','3cf261e3a9ffa4d111ffa2422d30932df2773c4b1acac73bb4fe7fbee8134bc2')
check(base/'final.zip','5dba9b5517ea388bb595a3708ed431cf150dafe72906ee36badc9065f68dcebe')
check(Path('bin_ref.csv'),'4b73ffa6325c007a6ebdb408e6833729b47e90679910cdad4e8d8451ba721327')
check(Path('okx_ref.csv'),'5b1220fde6a90896343acb69546d49992b047a2b3d582f0bb9dc9c48b60e611f')
m=json.loads((base/'hist96final/manifest.json').read_text())['markets']
z=zipfile.ZipFile(base/'final.zip')
panels={};audit=[];recs=[];trades=[]
for v in ('bin','okx'):
 ts=np.arange(1780099200000,1796083200000,900000) if v=='bin' else np.arange(1792627200000,1797811200000,900000)
 bars={}
 for c in m:
  if v=='bin':
   p=base/'hist96final'/(c+'.json'); check(p,m[c]['sha256']);d=json.loads(p.read_text())
  else:d=json.loads(z.read('archive/output/history.json' if c=='BTC' else 'alt-results/'+c+'.json'))
  a=pd.DataFrame(d['bars']).set_index('time')
  assert np.array_equal(a.index,ts) and np.isfinite(a.values).all() and (a>0).all().all()
  assert (a.high==a[['high','low','open','close']].max(axis=1)).all() and (a.low==a[['high','low','open','close']].min(axis=1)).all()
  f={int(k):x for k,x in d['rates'].items()}
  ena=v=='bin' and c=='ENA'
  missing={1782273600000} if ena else set()
  assert set(f)==set(ts[::16 if ena else 32])-missing and all(abs(x)<1 for x in f.values())
  a['fund']=pd.Series(f).reindex(ts,fill_value=0)
  a['rel']=a.volume/a.volume.shift().rolling(96).median()
  a['price']=(a.high>=1.02*a.open.shift(3))&(a.close<a.open)&(a.close<=.995*a.high)
  a['signal']=a.price&(a.rel>=1.5)
  a['wick']=a.high/a[['open','close']].max(axis=1)-1
  a['gap']=(a.open/a.close.shift()-1).abs()
  a['ret']=a.close.pct_change()
  bars[c]=a
  audit.append([v,c,len(a),len(f),len(missing),sum(a.wick>=.01),sum(a.gap>=.005),sum(a.signal)])
 panels[v]=(ts,bars)
pd.DataFrame(audit,columns='venue coin bars rates missing upper_wick_1pct gap_50bp signals'.split()).to_csv('coverage.csv',index=False)
for venue,(ts,bars) in panels.items():
 arrays={c:{k:g[k].values for k in g} for c,g in bars.items()}
 other=panels['bin' if venue=='okx' else 'okx'][1]
 candidates={}
 for c,a in arrays.items():
  if c=='BTC':continue
  for i in np.flatnonzero(a['signal'])+1:
   if i<len(ts):candidates.setdefault(i,[]).append((-a['rel'][i-1],c))
 for row in pd.read_csv(venue+'_ref.csv').itertuples():
  start,end={'Juni–November':(192,len(ts)),'Juni–August':(192,96*94),'September–November':(96*94,len(ts))}.get(row.window,(100,len(ts)))
  full=end==len(ts) and start in (100,192)
  duration=row.minutes//15
  for stress in ([False,True] if full else [False]):
   current={};book=[];free=5000.;blocked=0;excluded=0
   for i in sorted(candidates):
    if not start<=i<end:continue
    for coin,(close,proceeds,start_i,qty) in list(current.items()):
     if close<=i:
      free+=proceeds
      del current[coin]
    for neg,c in sorted(candidates[i]):
     if c in current:continue
     a=arrays[c]
     risk=a['wick'][i-1]>=.01 or a['gap'][i]>=.005
     if stress and risk:continue
     j=i+duration
     btc=arrays['BTC']
     if venue=='bin' and c=='ENA' and ts[i]<1782273600000<=ts[i]+duration*900000:
      excluded+=1;blocked+=1;continue
     if row.mode in ('btc','combined') and btc['close'][i-1]<.99*btc['open'][i-16]:
      blocked+=1;continue
     if row.mode in ('corr','combined') and any(not np.corrcoef(a['ret'][i-96:i],arrays[h]['ret'][i-96:i])[0,1]<.75 for h in current):
      blocked+=1;continue
     available=free-sum(qty*np.sum(arrays[h]['open'][start_i+1:i+1]*arrays[h]['fund'][start_i+1:i+1]) for h,(_,_,start_i,qty) in current.items())
     if available<1.0007:blocked+=1;continue
     amount=min(available/1.0007, (500 if -neg<2 else 750 if -neg<3 else 1000) if row.mode in ('adaptive','combined') else 1000)
     q=amount/a['open'][i]
     fee=amount*.0007
     free-=amount+fee
     ix=slice(i+1,min(end,j+1))
     fund=np.sum(a['open'][ix]*q*a['fund'][ix])
     proceeds=q*(a['open'][j] if j<end else a['close'][end-1])
     cost=fee+.0007*proceeds
     net=proceeds-amount-cost-fund
     current[c]=(j,proceeds*.9993-fund,i,q)
     book.append((c,i,j,net,cost,fund,risk))
   closed=[x[3] for x in book if x[2]<end]
   net=sum(x[3] for x in book);fee=sum(x[4] for x in book)
   if not stress:
    assert (len(closed),len(book)-len(closed),blocked)==(row.n,row.open,row.blocked)
    assert excluded==getattr(row,'excluded',0)
    for act,ref in [(net,row.net),(net-fee,row.stress),(fee,row.fees_slip),(sum(closed),row.realized),(sum(x[5] for x in book),row.funding),(net-sum(sorted([x for x in closed if x>0],reverse=True)[:3]),row.without3)]:
     assert abs(act-ref)<.00001,(act,ref,row)
   if full:
    matched=confirmed=0;no_net=0
    for c,i,j,gain,_,_,risk in book:
     t=ts[i-1]
     if t>=other[c].index[3] and t in other[c].index:
      matched+=1;hit=bool(other[c].at[t,'price']);confirmed+=int(hit)
      if not hit:no_net+=gain
     else:hit=None
     if not stress and row.Index<3:trades.append([venue,row.minutes,row.mode,c,ts[i],gain,risk,hit])
    recs.append([venue,row.minutes,row.mode,stress,len(book),net,net-fee,net-sum(sorted(closed,reverse=True)[:5]),sum(x[6] for x in book),matched,confirmed,no_net])
pd.DataFrame(recs,columns='venue minutes mode exclude_flags entries net double ex5 flagged overlap other_price_hit other_price_miss_pnl'.split()).to_csv('audit.csv',index=False,float_format='%.6f')
pd.DataFrame(trades,columns='venue minutes mode coin entry_ms net flagged other_price_hit'.split()).to_csv('leaders.csv',index=False,float_format='%.6f')
print('80 reference rows matched')
