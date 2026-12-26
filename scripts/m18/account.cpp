#include<bits/stdc++.h>
#include<sys/mman.h>
#include<fcntl.h>
using namespace std;
void check(){time_t t=time(0);if(localtime(&t)->tm_year>=127)exit(2);}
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
bool take[16568][3];
ofstream ledger;
struct Result{double ret,dd;int n;};
Result sim(int b,int m,int s,int h,int cost,int mode,int cap,int seed){
 check();mt19937 gen(seed);vector<Pos> pos;
 auto book=[&](Pos &p,int k,bool forced){double g;double val=p.value(min(k,p.h),g);if(forced)val-=.005*g; if(m<0)ledger<<b<<","<<s<<","<<cost<<","<<mode<<","<<p.i<<","<<p.amt<<","<<val<<"\n";return val;};
 double cash=1000,peak=1000,dd=0;int n=0;
 bool halt=false;
 for(int d=0;d<1900&&!halt;d++){
  if(pos.empty()&&dates[d].empty())continue;
  double start=cash,margin=0,used=0;
  for(auto &p:pos){double g;start+=p.value(p.age,g);margin+=.5*g;used+=p.risk*p.amt;}
  vector<int> q;
  for(int i:dates[d])if(a[i].b==b&&(m<0||a[i].m==m) && (mode==0 || (mode==1 && take[i][s<0]) || (mode==2 && !take[i][2])))q.push_back(i);
  double eq=start;
  for(int i:q){
   if((int)pos.size()>=cap)break;
   bool skip=false;for(auto &p:pos)if(a[i].block[p.i])skip=true;
   if(skip)continue;
   auto &e=a[i];auto u=e.x[s<0];double fee=cost*e.fee,risk=e.stop+fee*(2-s*e.stop);
   double scale=eq<=.9*peak?.25:eq<=.95*peak?.5:1;
   double amt=min({100.,min(.005*scale*eq,.015*eq-used)/risk,(eq-margin)/(.5+2*fee)});
   if(amt<1e-6)continue;
   pos.push_back({i,min(h,u.t),s,0,u.t,u.j,amt,risk,fee,u.fill});n++;
   eq-=2*fee*amt;used+=risk*amt;margin+=amt*.5;
  }
  if(pos.empty())continue;
   for(int k=1;k<=1440;k++){
    eq=cash;double gross=0;int live=0;
    for(auto &p:pos){double g;int l=min(p.age+k,p.h);eq+=p.value(l,g);gross+=g;live+=l<p.h;}
    peak=max(peak,eq);dd=max(dd,1-eq/peak);
    if(eq<=.97*start||eq<=.85*peak||eq<=.05*gross){
     for(auto &p:pos)book(p,p.age+k,true);cash=eq-.005*gross;dd=max(dd,1-cash/peak);halt=cash<=.85*peak||eq<=.05*gross;pos.clear();break;
    }
    if(!live)break;
   }
  for(int i=int(pos.size())-1;i>=0;i--){
   auto &p=pos[i];p.age+=1440;
   if(p.age>=p.h){double g;cash+=book(p,p.h,false);pos.erase(pos.begin()+i);}
  }
 }
 return {cash-1000,dd,n};
}
int main(int argc,char**argv){
 setenv("TZ","Europe/Vienna",1);tzset();check();
 v=(Rate*)mmap(0,sizeof(Rate)*16568,PROT_READ,MAP_SHARED,open("series",O_RDONLY),0);
 ifstream f("meta");int i;
 while(f>>i){
  auto &e=a[i];e.id=i;f>>e.d>>e.n>>e.fee>>e.stop>>e.rank>>e.b>>e.m;
  for(auto &u:e.x)f>>u.t>>u.j>>u.fill;
  int n;f>>n;while(n--){int j;f>>j;e.block.set(j);}
  dates[e.d].push_back(i);
 }
 check();
 if(!f.eof() || v==MAP_FAILED) return 1;
 ifstream flags("flags");
 int count=0;
 while(flags>>i){for(int k=0;k<3;k++)flags>>take[i][k];count++;}
 assert(count==15127);
 for(auto &q:dates)sort(q.begin(),q.end(),[](int i,int j){return a[i].n<a[j].n;});
 ledger.open("ledger18.csv");ledger<<setprecision(14)<<"block,s,cost,rule,id,amt,pnl\n";
 cout<<setprecision(14)<<"block,s,cost,rule,m,net,dd,n\n";
 for(int b:{0,1})for(int s:{1,-1})for(int c:{1,2})for(int m:{-1,0,1})for(int z=0;z<(m<0?3:1);z++){
  auto r=sim(b,m,s,7200,c,z,3,0);
  cout<<b<<","<<s<<","<<c<<","<<z<<","<<m<<","<<r.ret<<","<<r.dd<<","<<r.n<<"\n";
 }
}
