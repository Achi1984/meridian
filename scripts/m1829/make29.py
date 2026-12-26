import sys
sys.path.insert(0,'../m1826')
from analysis26 import *
def panel():
 e=base('events')
 h=read('../feat29/data.csv').merge(read('../peers29/data.csv')[['id','h','peer']],on=['id','h'],validate='1:1')
 h=h.merge(e,on='id',validate='m:1')
 assert len(h)==76390 and h.day.max()<='2026-11-24'
 h.day=pd.to_datetime(h.day)
 h['week']=h.day.dt.to_period('W').dt.start_time
 h['year']=h.day.dt.year
 h['recovery']=(h.breadth>=.5)&(h.prior<.5)
 assert h.groupby(['day','h']).recovery.nunique().max()==1
 h['score']=sum(h.coinret-h[k] for k in ('btc','eth','market','peer'))/4
 h['weak']=h.score<0
 h['label']=np.select([h.breadth.isna()|h.prior.isna(),~h.recovery,h.score.isna(),~h.weak,(h.coinret<0)&h.prev.isna(),(h.coinret<0)&(h.prev>0),h.coinret<=0],['missing','outside','missing','control','missing','sell','none'],'bounce')
 return h
def main():
 h=panel();q=h[h.h==24].copy()
 assert q.score.notna().all()
 print(q.groupby('b').recovery.sum(),q[q.recovery&q.yes.eq(1)].groupby('b').day.nunique())
 check();q['recover']=q.recovery.astype(int)
 check();q[['id','recover','score']].to_csv('order',sep=' ',header=False,index=False)
 for name in ['delayed','random']:
  check();s=Path('../audited25/'+name+'.cpp').read_text()
  s=s.replace('using namespace std;', 'using namespace std;\nint rec[16568];double score[16568];int how;')
  s=s.replace('v=(Rate*)mmap','''check();ifstream rk("order");int key;while(rk>>key)rk>>rec[key]>>score[key];assert(rk.eof());check();
 v=(Rate*)mmap''')
  if name=='random':
   s=s.replace("if(mode=='R'||mode=='F')shuffle","if((mode=='R'||mode=='F')&&!q.empty()&&rec[q.front()])shuffle")
  else:
   s=s.replace('double eq=entering;', '''if(!q.empty()&&rec[q.front()]){
    if(how==1)stable_sort(q.begin(),q.end(),[](int i,int j){return a[i].rank<a[j].rank;});
    if(how==2)stable_sort(q.begin(),q.end(),[](int i,int j){return score[i]<score[j];});
   }
   double eq=entering;''')
   s=s.replace('<<lag<<','<<how<<","<<lag<<').replace('"lag,b,','"how,lag,b,').replace('for(int h:{0,1,5,15})','for(how=0;how<3;how++)for(int h:{0,1,5,15})')
  check();Path(name+'.cpp').write_text(s)
if __name__=='__main__':main()
