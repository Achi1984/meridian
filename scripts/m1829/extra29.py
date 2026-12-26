from study29 import *
def main():
 a=data29()
 rows=[]
 for rule in [0,1]:
  e=a if not rule else a[a.yes==1]
  for (h,b),p in e.groupby(['h','b']):
   for y,g in [('total',p),('recovery',p[p.recovery]),('outside',p[~p.recovery])]:
    rows.append([rule,h,b,y,len(g),g.day.nunique(),g.R1.mean(),g.groupby('day').R1.mean().mean(),g.ret.mean()])
 save(pd.DataFrame(rows,columns='rule h b subset n days signal_R day_R net_return'.split()),'all_signals')
 x=a[(a.h==24)&a.recovery&(a.yes==1)].sort_values(['day','score','coin'])
 comp=[]
 for d,g in x.groupby('day'):
  if len(g)<2:continue
  first=g.iloc[0];last=g.iloc[-1];low=g.sort_values(['coinret','coin']).iloc[0]
  comp.append([d,first.b,len(g),first.id,first.R1,last.R1,g.R1.mean(),low.id,first.score])
 y=pd.DataFrame(comp,columns='day b n id first last average lowest_id score'.split())
 save(y,'simultaneous')
 print(y.groupby('b')[['first','last','average']].mean())
 print(read('benchmarks.csv').query("h==24").round(4).to_string(index=False))
if __name__=='__main__':main()
