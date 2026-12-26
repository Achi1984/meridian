#include<bits/stdc++.h>
#include<sys/mman.h>
#include<fcntl.h>
using namespace std;
void check(){time_t t=time(0);if(localtime(&t)->tm_year>=127)exit(2);}
struct Rate{double p[7201],f[7201];};
Rate *v,*bench;
int H,C;
double hedgeBeta[16568][3],kf[16568][3];
bool take[16568];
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
 double z=amt*(s*(price-1)-fee*(1+ex));
 if(!H)return z;
 auto &b=bench[2*a[i].d+H-1];
 double x=b.p[k],f=b.f[k],mult=1;
 if(k>=j&&j<h){x=.5*(x+b.p[j]);f=.5*(f+b.f[j]);mult=.5;}
 double B=hedgeBeta[i][H];
 if(k<h)gross+=amt*abs(B)*b.p[k]*mult;
 return z+amt*(B*(x-1-f)-abs(B)*kf[i][H]*C*(1+x));
 }
};

ofstream ledger;
struct Result{double ret,dd;int n;};
Result sim(int b,int m,int s,int h,int cost,int mode,int cap,int seed){
 check();mt19937 gen(seed);vector<Pos> pos;
 auto book=[&](Pos &p,int k,bool forced){double g;double val=p.value(min(k,p.h),g);if(forced)val-=.005*g; if(m<0)ledger<<H<<","<<b<<","<<s<<","<<cost<<","<<mode<<","<<p.i<<","<<p.amt<<","<<val<<"\n";return val;};
 double cash=1000,peak=1000,dd=0;int n=0;
 bool halt=false;
 for(int d=0;d<1900&&!halt;d++){
  if(pos.empty()&&dates[d].empty())continue;
  double start=cash,margin=0,used=0;
  for(auto &p:pos){double g;start+=p.value(p.age,g);margin+=.5*g;used+=p.risk*p.amt;}
  vector<int> q;
  for(int i:dates[d])if(a[i].b==b&&(m<0||a[i].m==m) && (mode==0 || take[i]))q.push_back(i);
  double eq=start;
  for(int i:q){
   if((int)pos.size()>=cap)break;
   bool skip=false;for(auto &p:pos)if(a[i].block[p.i])skip=true;
   if(skip)continue;
   auto &e=a[i];auto u=e.x[s<0];double fee=cost*e.fee,risk=e.stop+fee*(2-s*e.stop);
   double B=hedgeBeta[i][H],ratio=1+abs(B),kr=kf[i][H]*cost;
   risk+=abs(B)*(e.stop+kr*(2-copysign(e.stop,B)));
   double fees=fee+abs(B)*kr;
   double scale=eq<=.9*peak?.25:eq<=.95*peak?.5:1;
   double amt=min({100./ratio,min(.005*scale*eq,.015*eq-used)/risk,(eq-margin)/(.5*ratio+2*fees)});
   if(amt<1e-6)continue;
   pos.push_back({i,min(h,u.t),s,0,u.t,u.j,amt,risk,fee,u.fill});n++;
   eq-=2*fees*amt;used+=risk*amt;margin+=amt*.5*ratio;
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
 v=(Rate*)mmap(0,sizeof(Rate)*16568,PROT_READ,MAP_SHARED,open("../v44/series",O_RDONLY),0);
 check();ifstream f("../v44/meta");int i;
 while(f>>i){
  auto &e=a[i];e.id=i;f>>e.d>>e.n>>e.fee>>e.stop>>e.rank>>e.b>>e.m;
  for(auto &u:e.x)f>>u.t>>u.j>>u.fill;
  int n;f>>n;while(n--){int j;f>>j;e.block.set(j);}
  dates[e.d].push_back(i);
 }
 check();
 if(!f.eof() || v==MAP_FAILED) return 1;

 check();bench=(Rate*)mmap(0,sizeof(Rate)*3800,PROT_READ,MAP_SHARED,open("anchor.bin",O_RDONLY),0);
 assert(bench!=MAP_FAILED);
 check();ifstream flags("flags");
 int count=0;
 while(flags>>i){
  flags>>take[i]>>hedgeBeta[i][1]>>hedgeBeta[i][2]>>kf[i][1]>>kf[i][2];count++;
  assert(a[i].id==i&&bench[2*a[i].d].p[0]==1&&bench[2*a[i].d+1].p[0]==1);
 }
 assert(count==15127&&flags.eof());
 for(auto &q:dates)sort(q.begin(),q.end(),[](int i,int j){return a[i].n<a[j].n;});
 check();ledger.open("ledger.csv");ledger<<setprecision(16)<<"hedge,b,s,c,rule,id,amt,pnl"<<endl;
 check();ofstream all("all.csv");all<<setprecision(16)<<"hedge,c,id,ret,anchor,fin,fee"<<endl;
 cout<<setprecision(16)<<"hedge,b,c,rule,net,dd,n"<<endl;
 for(H=0;H<3;H++)for(C=1;C<=2;C++){
  check();
  for(auto &q:dates)for(int i:q){
   auto &e=a[i];auto u=e.x[1];double g;
   Pos p={i,u.t,-1,0,u.t,u.j,1.,0,C*e.fee,u.fill};
   double x=1,f=0;
   if(H){
    auto &b=bench[2*e.d+H-1];
    x=b.p[u.t];f=b.f[u.t];
    if(u.j<u.t){x=.5*(x+b.p[u.j]);f=.5*(f+b.f[u.j]);}
   }
   all<<H<<","<<C<<","<<i<<","<<p.value(u.t,g)/(1+abs(hedgeBeta[i][H]))<<","<<x-1<<","<<f<<","<<kf[i][H]*C*(1+x)<<"\n";
  }
  for(int b:{0,1})for(int z:{0,1}){
   auto r=sim(b,-1,-1,7200,C,z,3,0);
   cout<<H<<","<<b<<","<<C<<","<<z<<","<<r.ret<<","<<r.dd<<","<<r.n<<endl;
  }
 }
}
