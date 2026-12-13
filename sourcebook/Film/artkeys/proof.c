#include <stdint.h>
#include <math.h>
#include <stdlib.h>
typedef struct {float x,y,z;} point;
static inline float edge(point a,point b,float x,float y){return (b.x-a.x)*(y-a.y)-(b.y-a.y)*(x-a.x);}
__declspec(dllexport) void draw(uint8_t* pix,int w,int h,const point* verts,const uint32_t* tri,const float* lum,int n){
    float *zbuf=calloc(w*h,sizeof(float));
    for(int i=0;i<n;i++){
        const uint32_t *t=tri+3*i;
        point a=verts[t[0]], b=verts[t[1]], c=verts[t[2]];
        if(a.z<=0 || b.z<=0 || c.z<=0)continue;
        int x0=fmaxf(0,floorf(fminf(a.x,fminf(b.x,c.x))));
        int y0=fmaxf(0,floorf(fminf(a.y,fminf(b.y,c.y))));
        int x1=fminf(w-1,ceilf(fmaxf(a.x,fmaxf(b.x,c.x))));
        int y1=fminf(h-1,ceilf(fmaxf(a.y,fmaxf(b.y,c.y))));
        float ar=edge(a,b,c.x,c.y);
        if(fabsf(ar)<1.e-7f)continue;
        uint8_t value=(uint8_t)(.5f+255.f*lum[t[0]]);
        for(int y=y0;y<=y1;y++){
            for(int x=x0;x<=x1;x++){
                float u=edge(b,c,x+.5f,y+.5f)/ar, v=edge(c,a,x+.5f,y+.5f)/ar;
                if(u<-.000002f || v<-.000002f || u+v>1.000002f)continue;
                float depth=c.z+u*(a.z-c.z)+v*(b.z-c.z);
                if(depth>zbuf[y*w+x]){zbuf[y*w+x]=depth;pix[y*w+x]=value;}
            }
        }
    }
    free(zbuf);
}
