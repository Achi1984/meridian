from datetime import datetime,date
from zoneinfo import ZoneInfo
from pathlib import Path
def guard():
 if datetime.now(ZoneInfo('Europe/Vienna')).year>=2027:raise SystemExit(2)
guard();s=Path('../audited25/random.cpp').read_text()
o=date(2021,12,1)
a,b=[(date(i,1,1)-o).days for i in [2025,2026]]
s=s.replace('struct Trade{int w;','struct Trade{int w;').replace('bool slow;', 'bool slow; double years[10000][2][3];')
s=s.replace('vector<Trade> trades;', 'vector<Trade> yr[2];vector<Trade> trades;')
s=s.replace('st[ph[p.i]-1].cap',f'if(ph[p.i]==3&&a[p.i].d>={a})yr[a[p.i].d>={b}].push_back(trades.back());st[ph[p.i]-1].cap')
s=s.replace(' vector<int> w(280);',''' for(int j=0;j<2;j++){
  auto &z=yr[j];double week[280]={};auto &y=years[seed-18240000][j]; y[0]=y[1]=0;y[2]=z.size();
  for(auto u:z){week[u.w]+=u.p;y[0]+=u.p;}
  vector<int> ix(280);iota(ix.begin(),ix.end(),0);
  partial_sort(ix.begin(),ix.begin()+5,ix.end(),[&](int i,int k){return week[i]!=week[k]?week[i]>week[k]:i<k;});
  bool cut[280]={};for(int i=0;i<5;i++)if(week[ix[i]]>0)cut[ix[i]]=true;
  stable_sort(z.begin(),z.end(),[](Trade u,Trade v){return u.p>v.p;});
  for(int i=0;i<z.size();i++)if(!cut[z[i].w]&&(i>=10||z[i].p<=0))y[1]+=z[i].p;
 }
 vector<int> w(280);''')
s=s.replace('for(int b:{0,1})for(char m:string("AZRF"))','for(int b:{1})for(char m:string("RF"))')
s=s.replace('check();ofstream out(','''check();ofstream extra("years.csv");extra<<setprecision(16)<<"c,mode,run,y25,b25,n25,y26,b26,n26\\n";
 check();ofstream out(''').replace('auto u=r[j];out<<','''extra<<c<<","<<m<<","<<j;for(auto &yy:years[j])for(auto t:yy)extra<<","<<t;extra<<"\\n";auto u=r[j];out<<''')
guard();Path('random/years.cpp').write_text(s)
