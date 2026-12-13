/* Uniform lanes of the ivory and slightly bevelled black keys in grand.py.
   Test every weighted hand vertex against the actual hinge pose. */
#include <math.h>
#include <stdint.h>
#define MIN(a,b) ((a)<(b)?(a):(b))
#define MAX(a,b) ((a)>(b)?(a):(b))
static inline float dist(const float* q,const float* v){
    return q[0]*v[0]+q[1]*v[1]+q[2]*v[2]+q[3];
}
__declspec(dllexport) void test(int nf,int nv,const float* xform,const float* pts,
    const uint16_t* ids,const float* wt,const float* keys,const float* roll,float* result) {
    int lane[1601][4]={0},count[1601]={0};
    float lo[88],hi[88];
    for(int k=0;k<88;k++){
        float x=keys[k*3];
        lo[k]=(k<87&&keys[3*k+5]>74.5f)?keys[3*k+3]+.68f:x-1.132f;
        hi[k]=(k>0&&keys[3*k-1]>74.5f)?keys[3*k-3]-.68f:x+1.132f;
        for(int n=0;n<=1600;n++)if(fabsf(.1f*n-80.f-x)<1.27f)lane[n][count[n]++]=k;
    }
    for (int f=0;f<nf;f++) {
        const float* M=xform+f*58*16;
        const float* P=roll+f*88;
        float c[88],s[88];
        for(int k=0;k<88;k++){c[k]=cosf(P[k]*.049f);s[k]=sinf(P[k]*.049f);}
        float* r=result+f*7;
        for(int i=0;i<nv;i++){
            const float* v=pts+3*i;
            const float* w=wt+4*i;
            const uint16_t* I=ids+4*i;
            float z=0.f;
            for(int j=0;j<4 && w[j]>0;j++)z+=w[j]*dist(M+16*I[j]+8,v);
            if(z>75.25f||z<71.1f)continue;
            float x=0.f,y=0.f;
            for(int j=0;j<4 && w[j]>0;j++){
                const float* m=M+16*I[j];
                x+=w[j]*dist(m,v);
                y+=w[j]*dist(m+4,v);
            }
            if(y>.2f||y<-19.5f||fabsf(x)>62.f)continue;
            int n=(int)(x*10.f+800.f);
            for(int j=0;j<count[n];j++){
                int k=lane[n][j];
                if(P[k]>.018f)continue;
                float h=c[k]*(z-73.f)+s[k]*(y+24.f)+73.f;
                float d=c[k]*(y+24.f)-s[k]*(z-73.f)-24.f;
                float a=fabsf(x-keys[k*3]),pen;
                if(keys[3*k+2]>74.5f){
                    float b=MIN(1.f,MAX(0.f,(h-75.10f)/.15f));
                    float len=MIN(1.f,(h-71.15f)/3.95f);
                    float line=MIN(.577f-.025f*len-.068f*b-a,-5.28f-.36f*len-.12f*b-d);
                    pen=MIN(line,75.25f-h);
                } else{
                    float lip=MIN(1.132f-a,d+5.12f);
                    float stem=MIN(x-lo[k],hi[k]-x);
                    float line=MAX(lip,stem);
                    pen=MIN(74.f-h,MIN(line,-d));
                }
                if(pen>r[0]){r[0]=pen;r[1]=k+21;r[2]=I[0];r[3]=x;r[4]=y;r[5]=z;r[6]=i;}
            }
        }
    }
}
