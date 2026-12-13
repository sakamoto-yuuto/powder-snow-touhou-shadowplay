/* CPU pixel-level UV diagnostic for the CRT. One perturbed wedge marks upper right. */
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
typedef struct {float x,y,z;} point;
typedef struct {float u,v;} coord;
static inline float edge(point a,point b,float x,float y){return (b.x-a.x)*(y-a.y)-(b.y-a.y)*(x-a.x);}
static inline float test_chart(float u,float v){
    float x=4.f*(u-.5f),y=3.f*(v-.5f),radius=sqrtf(x*x+y*y);
    float value=((int)floorf((x+2)*2)+(int)floorf((y+1.5f)*2))%2==0?.28f:.56f;
    if(radius<1.29f)value=.045f;
    if(radius<1.255f)value=.96f;
    if(radius<1.21f)value=.1f;
    if(radius<1.16f)value=.88f;
    if(radius<.95f)value=.15f;
    if(radius<.92f)value=.98f;
    if(radius<.85f)value=.1f;
    if(radius<.82f)value=.5f;
    if(radius<.7f)value=.98f;
    if(radius<.48f)value=x>.05f&&y<-.05f?.06f:.78f;
    if(fabsf(x)<.012f || fabsf(y)<.012f)value=.14f;
    if(radius<.1f)value=.03f;
    if(radius<.047f)value=1.f;
    if(fabsf(x)<.99f && fabsf(y)>.43f && fabsf(y)<.49f)value=fabsf(y)>.46f?.0f:1.f;
    if(fabsf(x)>1.45f && fabsf(x)<1.68f && fabsf(y)<.75f)value=.51f+.49f*cosf((y+.56f)*53.f);
    return value;
}
__declspec(dllexport) void chart(uint8_t* pix,int w,int h,const point* verts,const uint32_t* tri,const float* lum,int n,const coord* uv){
    float *zbuf=calloc(w*h,sizeof(float));
    for(int i=0;i<n;i++){
        const uint32_t *t=tri+3*i;
        point a=verts[t[0]],b=verts[t[1]],c=verts[t[2]];
        if(a.z<=0 || b.z<=0 || c.z<=0)continue;
        int x0=fmaxf(0,floorf(fminf(a.x,fminf(b.x,c.x))));
        int y0=fmaxf(0,floorf(fminf(a.y,fminf(b.y,c.y))));
        int x1=fminf(w-1,ceilf(fmaxf(a.x,fmaxf(b.x,c.x))));
        int y1=fminf(h-1,ceilf(fmaxf(a.y,fmaxf(b.y,c.y))));
        float ar=edge(a,b,c.x,c.y);if(fabsf(ar)<1.e-7f)continue;
        coord p=uv[t[0]],q=uv[t[1]],r=uv[t[2]];
        for(int y=y0;y<=y1;y++){
            for(int x=x0;x<=x1;x++){
                float u=edge(b,c,x+.5f,y+.5f)/ar,v=edge(c,a,x+.5f,y+.5f)/ar,d=1-u-v;
                if(u<-.000002f || v<-.000002f || d<-.000002f)continue;
                float z=a.z*u+b.z*v+c.z*d;
                if(z<=zbuf[y*w+x])continue;
                float l=lum[t[0]];
                if(p.u>=0)l=test_chart((p.u*a.z*u+q.u*b.z*v+r.u*c.z*d)/z,(p.v*a.z*u+q.v*b.z*v+r.v*c.z*d)/z);
                pix[y*w+x]=(uint8_t)(l*255.f+.5f);zbuf[y*w+x]=z;
            }
        }
    }
    free(zbuf);
}
