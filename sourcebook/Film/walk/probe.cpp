#include <cmath>
#include <algorithm>
#include <cstdint>
// Isolated CPU diagnostics only. Coordinates are screen x, screen y, camera z.
extern "C" __declspec(dllexport) void skin(int n, const float* vertices,const uint16_t* ids, const float* weights, const float* aff, float* output) {
    for(int i=0;i<n;i++){
        const float* v=vertices+3*i;
        float x=0,y=0,z=0;
        for(int j=0;j<4;j++){
            float w=weights[4*i+j];
            if (w==0)continue;
            const float* m=aff+12*ids[4*i+j];
            x+=w*(m[0]*v[0]+m[1]*v[1]+m[2]*v[2]+m[3]);
            y+=w*(m[4]*v[0]+m[5]*v[1]+m[6]*v[2]+m[7]);
            z+=w*(m[8]*v[0]+m[9]*v[1]+m[10]*v[2]+m[11]);
        }
        auto p=output+3*i;
        p[0]=x;p[1]=y;p[2]=z;
    }
}
extern "C" __declspec(dllexport) void zbuffer(int n,int width,int height,const uint32_t* tris,const float *screen,
 const uint16_t *part,float *depth,uint16_t *layer,int perspective){
    for (int t=0;t<n;t++){
        const float* a=screen+3*tris[t*3],*b=screen+3*tris[t*3+1],*c=screen+3*tris[t*3+2];
        if(std::min(a[2],std::min(b[2],c[2]))<.002f)continue;
        int x0=std::max(0,(int)std::ceil(std::min(a[0],std::min(b[0],c[0]))));
        int x1=std::min(width-1,(int)std::floor(std::max(a[0],std::max(b[0],c[0]))));
        if(x1<x0)continue;
        int y0=std::max(0,(int)std::ceil(std::min(a[1],std::min(b[1],c[1]))));
        int y1=std::min(height-1,(int)std::floor(std::max(a[1],std::max(b[1],c[1]))));
        if(y1<y0)continue;
        float bx=b[0]-a[0],by=b[1]-a[1],cx=c[0]-a[0],cy=c[1]-a[1];
        float det=bx*cy-by*cx;if (std::abs(det)<1.e-7f)continue;
        float r=1.0f/det;
        float za=perspective?1/a[2]:a[2],zb=perspective?1/b[2]:b[2],zc=perspective?1/c[2]:c[2];
        for(int y=y0;y<=y1;y++){
            const float dy=y-a[1];
            for(int x=x0;x<=x1;x++){
                float dx=x-a[0];
                float u=(dx*cy-dy*cx)*r;
                if (u<-.0001f||u>1.0001f)continue;
                float v=(bx*dy-by*dx)*r;
                if (v<-.0001f||u+v>1.0001f)continue;
                float z=za+u*(zb-za)+v*(zc-za);
                if(perspective)z=1/z;
                int i=y*width+x;
                if(z<depth[i]){depth[i]=z;layer[i]=part[t];}
            }
        }
    }
}
