// Tiny, single-threaded orthographic proof renderer. No production shaders.
#include <cmath>
#include <algorithm>
#include <vector>
#include <cstdint>
using namespace std;
struct Screen { float x,y,z,r,g,b; };
inline float sat(float f){return min(1.f,max(0.f,f));}
extern "C" __declspec(dllexport) void draw(int w,int h,float z0,float extent,float angle,const float* v,int nv,
            const uint32_t* tri,int nf,uint8_t* image,float* depth) {
 const float s=sinf(angle),c=cosf(angle),sf=h/extent;
 vector<Screen> out(nv);
 for(int i=0;i<nv;++i){
    auto p=v+i*12;Screen &a=out[i];
    a.x=w*.5f+sf*(c*p[0]+s*p[1]); a.y=h*.5f-sf*(p[2]-z0); a.z=s*p[0]-c*p[1];
    float n=-.43f*p[3]-.62f*p[4]+.654f*p[5];
    float lite=sat(n*6.f+.88f),shade=.81f+.132f*lite+.075f*sat(n);
    float hue=.0f;
    const int key=int(p[11]);
    if(key==1){
      float dark=sat((p[2]-137.62f-.58f*fabsf(p[0]-.47f)+1.66f*sat((p[1]+2.8f)/6.25f))/.32f+.5f);
      hue=(1.f-lite)*.089f+.163f*dark;
      shade=.904f+.078f*lite+.038f*sat(n)-.136f*dark;
    } else if(key==2)shade=1.f;
    else if(key==3)shade=.77f+.136f*lite+.19f*sat(n);
    else if(key==4){shade=.948f+.055f*sat(n);hue=.013f;}
    a.r=255.f*sat(p[6]*shade);a.g=255.f*sat(p[7]*(shade-.52f*hue));a.b=255.f*sat(p[8]*(shade-.42f*hue));
 }
 for(int i=0;i<nf;i++){
    const auto f=tri+i*3;
    const Screen &a=out[f[0]],&b=out[f[1]],&c=out[f[2]];
    int x0=ceilf(max(0.f,min(a.x,min(b.x,c.x)))), x1=int(min(float(w-1),max(a.x,max(b.x,c.x))));
    int y0=ceilf(max(0.f,min(a.y,min(b.y,c.y)))), y1=int(min(float(h-1),max(a.y,max(b.y,c.y))));
    if(x1<x0||y1<y0)continue;
    float x=b.x-a.x,y=b.y-a.y,u=c.x-a.x,v=c.y-a.y;
    float det=x*v-y*u;
    if(fabsf(det)<1.e-7f)continue;
    float inv=1.f/det;
    for(int m=y0;m<=y1;m++)for(int k=x0;k<=x1;k++){
       float dx=k-a.x,dy=m-a.y;
       float p=(dx*v-dy*u)*inv,q=(dy*x-dx*y)*inv,r=1.f-p-q;
       if(min(r,min(p,q))<-.00002f)continue;
       int j=m*w+k;
       float z=a.z*r+b.z*p+c.z*q;
       if(z<=depth[j])continue;
       depth[j]=z;
       image[j*3]=int(a.r*r+b.r*p+c.r*q);
       image[j*3+1]=int(a.g*r+b.g*p+c.g*q);
       image[j*3+2]=int(a.b*r+b.b*p+c.b*q);
    }
 }
}
