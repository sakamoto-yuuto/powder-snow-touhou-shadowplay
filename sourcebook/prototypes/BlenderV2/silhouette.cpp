// Project all skinned triangles. Interior directed edges cancel; integrate the remaining
// positive winding spans on a subpixel grid. No depth sort is needed for a single solid ink.
#include <algorithm>
#include <vector>
#include <cstdint>
#include <cmath>
#include <cstring>
using namespace std;
struct Point {float x,y;};
struct Event {int x,w; bool operator<(const Event& b) const {return x<b.x;}};
struct Edge {int a,b;};
struct Face {int a,b,c;};
extern "C" __declspec(dllexport) void cover(
 int width,int height,int nv,int nf,int ne,const float* positions,const float* ids,const float* weights,
 const Face* faces,const Edge* edges,const Face* f2e,const float* matrices,const float* vp,
 unsigned char* dst) {
 constexpr int A=8;
 vector<Point> xy(nv);vector<short> ticks(ne,0);
 for(int i=0;i<nv;++i){
  auto p=positions+3*i;float x=0,y=0,z=0;
  for(int j=i*4;j<i*4+4;++j){
   float w=weights[j];if(w==0)break;
   auto b=matrices+(int)ids[j]*12;
   x+=w*(p[0]*b[0]+p[1]*b[1]+p[2]*b[2]+b[3]);
   y+=w*(p[0]*b[4]+p[1]*b[5]+p[2]*b[6]+b[7]);
   z+=w*(p[0]*b[8]+p[1]*b[9]+p[2]*b[10]+b[11]);
  }
  float inv=1.f/max(.018f,x*vp[12]+y*vp[13]+z*vp[14]+vp[15]);
  xy[i]={(1+inv*(x*vp[0]+y*vp[1]+z*vp[2]+vp[3]))*(A*.5f*width),(1+inv*(x*vp[4]+y*vp[5]+z*vp[6]+vp[7]))*(A*.5f*height)};
 }
 for(int i=0;i<nf;++i){
  auto f=faces[i],g=f2e[i];Point a=xy[f.a],b=xy[f.b],c=xy[f.c];
  float area=(b.x-a.x)*(c.y-a.y)-(b.y-a.y)*(c.x-a.x);
  if(area==0)continue;
  int s=area<0?-1:1;
  ticks[g.a]+=f.a<f.b?s:-s;ticks[g.b]+=f.b<f.c?s:-s;ticks[g.c]+=f.c<f.a?s:-s;
 }
 static thread_local vector<vector<Event>> rows;
 rows.resize(height*A);
 for(auto& row:rows)row.clear();
 for(int i=0;i<ne;++i)if(ticks[i]){
  Point a=xy[edges[i].a],b=xy[edges[i].b];int wt=ticks[i];if(a.y>b.y){swap(a,b);wt=-wt;}
  int begin=max(0,(int)ceilf(a.y-.5f)),end=min(height*A,(int)ceilf(b.y-.5f));if(begin>=end)continue;
  float step=(b.x-a.x)/(b.y-a.y);
  for(int r=begin;r<end;r++){
   int x=(int)floorf(a.x+step*((r+.5f)-a.y)+.5f);
   rows[r].push_back({clamp(x,0,width*A),wt});
  }
 }
 vector<int> acc(width+2),full(width+2);memset(dst,0,width*height);
 for(int r=0;r<height;++r){
  int lo=width,hi=-1;
  for(int sub=0;sub<A;++sub){
   auto& row=rows[r*A+sub];
   sort(row.begin(),row.end());
   int wind=0,left=0;
   for(Event e:row){
    if(!wind)left=e.x;
    wind+=e.w;
    if(!wind&&left<e.x){
     int x0=left/A,x1=(e.x-1)/A;
     lo=min(x0,lo);hi=max(x1,hi);
     if(x0==x1)acc[x0]+=e.x-left;
     else{
      acc[x0]+=A-left%A;acc[x1]+=e.x-x1*A;
      if(x1>x0+1){full[x0+1]+=A;full[x1]-=A;}
     }
    }
   }
  }
  int run=0;
  for(int x=lo;x<=hi;++x){run+=full[x];dst[r*width+x]=(unsigned char)(((run+acc[x])*255+32)/64);acc[x]=full[x]=0;}
 }
}
