// Single-threaded, textureless proof for the stage geometry and sightlines.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>
using namespace std;
struct Point { float x,y,z,r,g,b; };
static inline float sat(float v){return min(1.f,max(0.f,v));}
static inline float linear(float t){return t*t;}
extern "C" __declspec(dllexport) void stage(
    int w,int h,const float* m,const float* eye,const float* v,int nv,const uint32_t* tri,int nf,
    unsigned char* dst,float* depth,unsigned char* ids) {
    vector<Point> p(nv);
    auto dot=[](const float* a,const float* b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];};
    for(int i=0;i<nv;i++){
        const float* q=v+i*12;
        Point& a=p[i];
        const float z=dot(m+12,q)+m[15];
        a.z=z>.75f?1.f/z:0.f;
        a.x=(1.f+(dot(m,q)+m[3])*a.z)*w*.5f;
        a.y=(1.f-(dot(m+4,q)+m[7])*a.z)*h*.5f;
        const int cls=(int)q[11];
        const float n0=q[3],n1=q[4],n2=q[5];
        const float front=sat(-.43f*n0-.68f*n1+.59f*n2);
        float x=eye[0]-q[0],y=eye[1]-q[1],d=eye[2]-q[2];
        const float inv=1.f/max(1e-8f,sqrtf(x*x+y*y+d*d));
        x*=inv;y*=inv;d*=inv;
        const float edge=powf(1-sat(x*n0+y*n1+d*n2),4.f);
        const float gloss=q[9]*powf(sat((x-.43f)*n0*.5f+(y-.68f)*n1*.5f+(d+.59f)*n2*.5f),14.f);
        float light=.48f+.56f*front+.14f*sat(.76f*n0-.22f*n1+.54f*n2);
        float reflection=q[9]*.14f*edge+gloss*.42f;
        if(cls==1) {
            light=.50f+.39f*front+.19f*sat(.81f*n0-.55f*n1);
            reflection*=.25f;
        } else if(cls==2) {
            light=.53f+.39f*front;
            reflection+=.052f*edge;
        } else if(cls==5) {
            light=.55f+.13f*front;
        } else if(cls==6) {
            light= q[9]>.96f?1.f:(.84f+.12f*front+.11f*(front>.21f));
            reflection=0.f;
        } else if(cls==3) {
            light=.59f+.32f*front+.07f*sat(n2);
        }
        const float em=q[10];
        if(em>0.f) light=.78f+.20f*em;
        a.r=255*sat(q[6]*light+reflection*.86f);
        a.g=255*sat(q[7]*light+reflection);
        a.b=255*sat(q[8]*light+reflection*1.15f);
    }
    for(int j=0;j<nf;j++){
        auto idx=tri+3*j;
        const Point& a=p[idx[0]]; const Point& b=p[idx[1]]; const Point& c=p[idx[2]];
        if(a.z==0 || b.z==0 || c.z==0) continue;
        const float lx=max(0.f,min(a.x,min(b.x,c.x))),hx=min(float(w-1),max(a.x,max(b.x,c.x)));
        const float ly=max(0.f,min(a.y,min(b.y,c.y))),hy=min(float(h-1),max(a.y,max(b.y,c.y)));
        if(lx>hx || ly>hy)continue;
        const int x0=(int)ceilf(lx),x1=(int)hx,y0=(int)ceilf(ly),y1=(int)hy;
        if(x0>x1 || y0>y1) continue;
        const float dx=b.x-a.x,dy=b.y-a.y,ex=c.x-a.x,ey=c.y-a.y;
        const float area=dx*ey-ex*dy;
        if(fabsf(area)<1.e-9f) continue;
        const float inv=1.f/area;
        unsigned char cat=(int)v[12*idx[0]+11];
        for(int y=y0;y<=y1;y++){
            const float v1=(y-a.y)*ex,v2=(y-a.y)*dx;
            for(int x=x0;x<=x1;x++){
                const float r=(ey*(x-a.x)-v1)*inv, s=(v2-dy*(x-a.x))*inv,t=1-r-s;
                if(min(t,min(r,s))<-.00003f) continue;
                int k=y*w+x;
                const float zz=a.z*t+b.z*r+c.z*s;
                if(zz<=depth[k])continue;
                depth[k]=zz;
                ids[k]=cat;
                float tt=a.z*t/zz,rr=b.z*r/zz,ss=c.z*s/zz;
                dst[3*k]=(unsigned char)clamp(tt*a.r+rr*b.r+ss*c.r,0.f,255.f);
                dst[3*k+1]=(unsigned char)clamp(tt*a.g+rr*b.g+ss*c.g,0.f,255.f);
                dst[3*k+2]=(unsigned char)clamp(tt*a.b+rr*b.b+ss*c.b,0.f,255.f);
            }
        }
    }
}
