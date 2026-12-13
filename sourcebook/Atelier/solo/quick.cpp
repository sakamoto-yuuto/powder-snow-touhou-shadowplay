// Single threaded software rasterizer. Points in screen pixel coordinates, greater Z is nearer.
#include <cmath>
#include <algorithm>
#include <vector>
using namespace std;
struct Vec{
 float x,y,z;
 Vec operator+(Vec b)const{return {x+b.x,y+b.y,z+b.z};}
 Vec operator-(Vec b)const{return {x-b.x,y-b.y,z-b.z};}
 Vec operator*(float t)const{return {x*t,y*t,z*t};}
};
extern "C" __declspec(dllexport)
void raster(int W,int H,int nt,const int* tri,const Vec* v,const Vec* n,const Vec* c,
            unsigned char* img,int style,float scale) {
 vector<float>d(W*H,-1.e20f);
 vector<Vec>col(W*H),norm(W*H);
 for(int i=0;i<nt;i++){
  int j=tri[3*i], k=tri[3*i+1], l=tri[3*i+2];
  Vec a=v[j],b=v[k],e=v[l],ab=b-a,ac=e-a;
  float det=ab.x*ac.y-ab.y*ac.x;
  if(fabs(det)<1e-6f)continue;
  for(int y=max(0,int(min(a.y,min(b.y,e.y))));y<=min(H-1,int(max(a.y,max(b.y,e.y))));y++)
  for(int x=max(0,int(min(a.x,min(b.x,e.x))));x<=min(W-1,int(max(a.x,max(b.x,e.x))));x++){
   float p=((x-a.x)*ac.y-(y-a.y)*ac.x)/det,q=(ab.x*(y-a.y)-ab.y*(x-a.x))/det;
   if(p<0||q<0||p+q>1)continue;
   float z=a.z+ab.z*p+ac.z*q;
   int ix=y*W+x;
   if(z>d[ix]){
    d[ix]=z;
    col[ix]=c[i];
    norm[ix]=n[j]*(1-p-q)+n[k]*p+n[l]*q;
   }
  }
 }
 // Precompute the same 48 occlusion offsets only once per image.
 struct Sample { int x,y,r; };
 Sample samples[48]; int id=0;
 for(int r:{2,5,11,23})for(int k=0;k<12;k++){
    float a=k*0.52359877f+.16f*r;
    samples[id++]={int(r*cos(a)),int(r*sin(a)),r};
 }
 for(int y=0;y<H;y++)for(int x=0;x<W;x++){
  int ix=y*W+x;
  if(d[ix]<-1.e15)continue;
  float blocked=0;
  bool line=false;
  for(auto s:samples){
    int r=s.r, X=x+s.x, Y=y+s.y;
    if(X<0||X>=W||Y<0||Y>=H)continue;
    float dz=d[Y*W+X]-d[ix];
    if(r==2&&dz<-.48f*scale)line=true;
    blocked+=min(1.f,max(0.f,dz/r-.72f));
  }
  Vec m=norm[ix]; float z=1.f/sqrt(max(1.e-9f,m.x*m.x+m.y*m.y+m.z*m.z));m=m*z;
  float f=clamp(-.44f*m.x-.53f*m.y+.69f*m.z,0.f,1.f);
  float al=style==0?.29f+.66f*f:.59f+.24f*f+.14f*(f>.35f);
  al*=max(.31f,1.f-blocked/38.f);
  Vec c=style==0?Vec{.80f,.81f,.82f}:col[ix];
  if(style==1&&line)al*=.195f;
  if(style==1)al*=1.f-.3f*powf(clamp(1.f-m.z,0.f,1.f),4);
  Vec res=c*al;
  int p=0;
  for(float u:{res.x,res.y,res.z})img[ix*3+p++]=(unsigned char)(255*powf(clamp(u,.0f,1.f),1.f/2.2f));
 }
}
