#include<bits/stdc++.h>
#include<sys/mman.h>
#include<fcntl.h>
using namespace std;
void check(){time_t t=time(0);struct tm z;if(localtime_r(&t,&z)->tm_year>=127)exit(2);}
struct Rate{double p[7201],f[7201];};
Rate *v;
struct Exit{int t,j; double fill;};
struct Event{int id,d,n,b,m;double fee,stop,rank;Exit x[2];bitset<16568> block;} a[16568];
vector<int> dates[1900];
struct Pos{
 int i,h,s,age,t,j; double amt,risk,fee,fill;
 double value(int k,double &gross){
 auto &r=v[i];double p=k==t?fill:r.p[k], price=p-r.f[k],ex=p;
 gross=amt*p;
 if(k>=j&&j<h){price=.5*(price+r.p[j]-r.f[j]);ex=.5*(p+r.p[j]);gross*=.5;}
 if(k==h)gross=0;
 return amt*(s*(price-1)-fee*(1+ex));
 }
};
#include<omp.h>
struct Range{double lo=1e10,hi=-1e10,g=0;void add(double x,double y){lo=min(lo,x);hi=max(hi,x);g=max(g,y);}};
struct Bounds{Range day,hour[24];};
auto bd=new Bounds[16568][5];
struct Agg{
 double count=0,amt=0,pnl=0,hours=0,capital=0,even=0,full=0,blocked=0,old=0,other=0,forced=0;
 void add(Agg &u){count+=u.count;amt+=u.amt;pnl+=u.pnl;hours+=u.hours;capital+=u.capital;even+=u.even;full+=u.full;blocked+=u.blocked;old+=u.old;other+=u.other;forced+=u.forced;}
};
struct Result{double ret,dd,no5,no10,both;int n;};
struct Trade{int w;double p;int phase,rank;};
int ph[16568],band[16568],yes[16568];
struct Stage{double sum=0,no5=0,no10=0,both=0,cap=0;};
using Split=array<Stage,7>;
vector<int> datesU[1900];
bool slow;
Result sim(int b,int s,int cost,char mode,int seed,Agg *ag,Split &st){
 check();mt19937 gen(seed);vector<Pos> pos;pos.reserve(3);vector<int> q;
 double cash=1000,peak=1000,dd=0;bool halt=false;
 vector<Trade> trades;trades.reserve(1024);double weeks[280]={};double equal[16568];
 auto book=[&](Pos &p,int k,bool forced){
  int l=min(k,p.h);double g;double val=p.value(l,g);if(forced)val-=.005*g;
  Agg &u=ag[p.i];u.count++;u.amt+=p.amt;u.pnl+=val;u.hours+=l/60.;u.capital+=l/60.*p.amt;u.even+=equal[p.i];u.forced+=(forced&&l<p.h);
  int w=(a[p.i].d+2)/7;weeks[w]+=val;trades.push_back({w,val,ph[p.i],band[p.i]+4});
  st[ph[p.i]-1].cap+=p.amt*(l-.5*max(0,l-p.j))/1440.;return val;
 };
 for(int d=0;d<1900&&!halt;d++){
  if(pos.empty()&&dates[d].empty())continue;
  double start=cash,margin=0,used=0;
  for(auto &p:pos){double g;start+=p.value(p.age,g);margin+=.5*g;used+=p.risk*p.amt;}
  q.clear();
  for(int i:(mode=='U'?datesU[d]:dates[d]))if(a[i].b==b)q.push_back(i);
  if(mode=='R'||mode=='F')shuffle(q.begin(),q.end(),gen);
  if((mode=='F'||mode=='Z')&&!q.empty()&&!yes[q[0]])q.clear();
  double eq=start;int old=pos.size();double least=100;
  for(int i:q){
   if(pos.size()>=3){ag[i].full++;if(old==3)ag[i].old++;continue;}
   bool skip=false;for(auto &p:pos)if(a[i].block[p.i])skip=true;
   if(skip){ag[i].blocked++;continue;}
   auto &e=a[i];auto u=e.x[s<0];double fee=cost*e.fee,risk=e.stop+fee*(2-s*e.stop);
   double scale=eq<=.9*peak?.25:eq<=.95*peak?.5:1;
   double amt=min({100.,min(.005*scale*eq,.015*eq-used)/risk,(eq-margin)/(.5+2*fee)});
   if(amt<1e-6){ag[i].other++;continue;}
   pos.push_back({i,u.t,s,0,u.t,u.j,amt,risk,fee,u.fill});least=min(least,amt);
   eq-=2*fee*amt;used+=risk*amt;margin+=amt*.5;
  }
  if(pos.empty())continue;
  if((int)pos.size()>old){
   double total=0;for(int z=old;z<(int)pos.size();z++){if(mode=='G')pos[z].amt=least;total+=pos[z].amt;}
   for(int z=old;z<(int)pos.size();z++)equal[pos[z].i]=total/(pos.size()-old);
  }
  auto safe=[&](int hour){
   double low=cash,high=cash,g=0;
   for(auto &p:pos){auto &r=bd[p.i][p.age/1440];auto &u=hour<0?r.day:r.hour[hour];
    low+=u.lo*p.amt;high+=u.hi*p.amt;g+=u.g*p.amt;}
   return high+1e-8<peak&&1-(low-1e-8)/peak<dd&&low-1e-8>max({.97*start,.85*peak,.05*g});
  };
  if(slow||!safe(-1)){
   for(int k=1;k<=1440;k++){
    if(!slow&&(k-1)%60==0&&safe((k-1)/60)){k+=59;continue;}
    eq=cash;double gross=0;int live=0;
    for(auto &p:pos){double g;int l=min(p.age+k,p.h);eq+=p.value(l,g);gross+=g;live+=l<p.h;}
    peak=max(peak,eq);dd=max(dd,1-eq/peak);
    if(eq<=.97*start||eq<=.85*peak||eq<=.05*gross){
     for(auto &p:pos)book(p,p.age+k,true);cash=eq-.005*gross;dd=max(dd,1-cash/peak);halt=cash<=.85*peak||eq<=.05*gross;pos.clear();break;
    }
    if(!live)break;
   }
  }
  for(int i=int(pos.size())-1;i>=0;i--){
   auto &p=pos[i];p.age+=1440;
   if(p.age>=p.h){cash+=book(p,p.h,false);pos.erase(pos.begin()+i);}
  }
 }
 for(int m=1;m<=7;m++){
  auto &z=st[m-1];double wk[280]={};vector<Trade> t;
  for(auto u:trades)if(u.phase==m||u.rank==m){wk[u.w]+=u.p;z.sum+=u.p;t.push_back(u);}
  vector<int> h(280);iota(h.begin(),h.end(),0);
  partial_sort(h.begin(),h.begin()+5,h.end(),[&](int i,int j){return wk[i]!=wk[j]?wk[i]>wk[j]:i<j;});
  bool cut[280]={};for(int i=0;i<5;i++)if(wk[h[i]]>0)cut[h[i]]=true;
  partial_sort(t.begin(),t.begin()+min((int)t.size(),10),t.end(),[](Trade x,Trade y){return x.p!=y.p?x.p>y.p:x.w<y.w;});
  for(int i=0;i<(int)t.size();i++){auto u=t[i];bool ok=i>=10||u.p<=0;if(ok)z.no10+=u.p;if(!cut[u.w]){z.no5+=u.p;if(ok)z.both+=u.p;}}
 }
 vector<int> w(280);iota(w.begin(),w.end(),0);
 partial_sort(w.begin(),w.begin()+5,w.end(),[&](int i,int j){return weeks[i]!=weeks[j]?weeks[i]>weeks[j]:i<j;});
 bool excluded[280]={};for(int i=0;i<5;i++)if(weeks[w[i]]>0)excluded[w[i]]=true;
 int n=trades.size();partial_sort(trades.begin(),trades.begin()+min(n,10),trades.end(),[](Trade x,Trade y){return x.p!=y.p?x.p>y.p:x.w<y.w;});
 double no5=0,no10=0,both=0,sum=0;
 for(int i=0;i<n;i++){auto t=trades[i];sum+=t.p;bool ok=i>=10||t.p<=0;if(ok)no10+=t.p;if(!excluded[t.w]){no5+=t.p;if(ok)both+=t.p;}}
 assert(abs(sum-cash+1000)<1e-6);
 return {cash-1000,dd,no5,no10,both,n};
}
int main(int argc,char**argv){
 setenv("TZ","Europe/Vienna",1);tzset();check();int N=atoi(argv[1]);slow=argc>2;
 v=(Rate*)mmap(0,sizeof(Rate)*16568,PROT_READ,MAP_SHARED,open("../v44/series",O_RDONLY),0);
 check();ifstream f("../v44/meta");int i;vector<int> ids;
 while(f>>i){
  auto &e=a[i];e.id=i;f>>e.d>>e.n>>e.fee>>e.stop>>e.rank>>e.b>>e.m;
  for(auto &u:e.x)f>>u.t>>u.j>>u.fill;
  int n;f>>n;while(n--){int j;f>>j;e.block.set(j);}
  dates[e.d].push_back(i);ids.push_back(i);
 }
 assert(ids.size()==15127&&f.eof()&&v!=MAP_FAILED);
 for(int d=0;d<1900;d++){
  auto &q=dates[d];sort(q.begin(),q.end(),[](int i,int j){return a[i].n<a[j].n;});datesU[d]=q;
  stable_sort(datesU[d].begin(),datesU[d].end(),[](int i,int j){return a[i].rank<a[j].rank;});
 }
 string pre=slow?"slow":N==10000?"":"trial";
 check();ofstream out(pre+"paths.csv"),file(pre+"tape.csv");
 out<<setprecision(15)<<"b,s,c,mode,run,net,dd,no5,no10,both,n,p1,p2,p3,r0,r1,r2,r3\n";
 file<<setprecision(15)<<"b,s,c,mode,id,taken,amt,pnl,hours,capital,even,full,blocked,old,other,forced\n";
 check();ifstream input("flags");int id,p;while(input>>id>>p>>band[id]>>yes[id])ph[id]=p;
 for(int i:ids)assert(ph[i]>=1&&ph[i]<=3);
 check();ofstream phases(pre+"stress.csv");phases<<setprecision(15)<<"b,s,c,mode,phase,net,no5,no10,both,nominal_days,positive,positive_both\n";
 for(int s:{-1})for(int c:{1,2,3}){
 check();
 if(!slow){
 #pragma omp parallel for schedule(dynamic,30)
 for(int i:ids){
  auto &e=a[i];auto u=e.x[s<0];Pos p={i,u.t,s,0,u.t,u.j,1,0,c*e.fee,u.fill};
  for(int k=1;k<=((u.t+1439)/1440)*1440;k++){if((k-1)%1440==0)bd[i][k/1440]=Bounds{};
   double g;double val=p.value(min(k,u.t),g);auto &r=bd[i][(k-1)/1440];r.day.add(val,g);r.hour[(k-1)%1440/60].add(val,g);}
 }}
 for(int b:{0,1})for(char m:string("AZRF")){
  check();int n=(m=='R'||m=='F')?N:1;vector<Result> r(n);vector<Split> st(n);
  vector<vector<Agg>> agg(omp_get_max_threads(),vector<Agg>(16568));
  #pragma omp parallel for schedule(static)
  for(int j=0;j<n;j++)r[j]=sim(b,s,c,m,18240000+j,agg[omp_get_thread_num()].data(),st[j]);
  for(int j=0;j<n;j++){auto u=r[j];out<<b<<","<<s<<","<<c<<","<<m<<","<<j<<","<<u.ret<<","<<u.dd<<","<<u.no5<<","<<u.no10<<","<<u.both<<","<<u.n;for(auto v:st[j])out<<","<<v.sum;out<<"\n";}
  for(int i:ids)if(a[i].b==b){
   Agg u;for(auto &t:agg)u.add(t[i]);
   file<<b<<","<<s<<","<<c<<","<<m<<","<<i;
   for(double z:{u.count,u.amt,u.pnl,u.hours,u.capital,u.even,u.full,u.blocked,u.old,u.other,u.forced})file<<","<<z/n;
   file<<"\n";
  }
  for(int h=0;h<7;h++){
   double a[7]={};for(auto &u:st){auto z=u[h];a[0]+=z.sum;a[1]+=z.no5;a[2]+=z.no10;a[3]+=z.both;a[4]+=z.cap;a[5]+=z.sum>0;a[6]+=z.both>0;}
   phases<<b<<","<<s<<","<<c<<","<<m<<","<<h+1;for(auto val:a)phases<<","<<val/n;phases<<"\n";
  }
  out.flush();file.flush();cerr<<s<<" "<<c<<" "<<b<<" "<<m<<" "<<omp_get_wtime()<<endl;
 }
 }
}
