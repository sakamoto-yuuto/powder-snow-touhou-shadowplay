/* Skin B hands against the actual front/back planes of the paper. cm. */
#include <stdint.h>
#include <math.h>
#define max2(a,b) ((a)>(b)?(a):(b))
#define min2(a,b) ((a)<(b)?(a):(b))
__declspec(dllexport) void audit(int nf,int nc,int joint,const float *M,const float *p,const int32_t *ids,const float *w,float *out){
  for(int f=0;f<nf;++f){
    float *t=out+f*27;for(int j=0;j<27;++j)t[j]=99;
    for(int n=0;n<nc;++n){
      float x=0,y=0,z=0;
      const float *v=p+n*3;
      for(int j=0;j<4;++j){
        float a=w[4*n+j];if(a==0)continue;
        const float *P=M+12*(f*58+ids[4*n+j]);
        x+=a*(P[0]*v[0]+P[1]*v[1]+P[2]*v[2]+P[3]);
        y+=a*(P[4]*v[0]+P[5]*v[1]+P[6]*v[2]+P[7]);
        z+=a*(P[8]*v[0]+P[9]*v[1]+P[10]*v[2]+P[11]);
      }
      int i=ids[4*n]-joint;
      int g=i>=0 && i<15?i/3:5;
      float r=sqrtf(x*x+z*z);
      float dr=r-8.2f,b=fabsf(y+.064f)-.47f;
      float d=max2(dr,b);
      if (dr>0 && b>0)d=sqrtf(dr*dr+b*b);
      if(d<t[g])t[g]=d;
      if(d<t[6]){t[6]=d;t[7]=x;t[8]=y;t[9]=z;t[10]=i;}
      if(g<3 && r<7.73f) {
        float e=g==0?-.535f-y:y-.407f;
        if(e<t[11+g]){t[11+g]=e;t[14+3*g]=x;t[15+3*g]=y;t[16+3*g]=z;}
      }
      float e=fabsf(r-8.2f);
      if(y>-.42 && y<.3 && e<t[23])t[23]=e;
      if(g<3 && r<t[24+g])t[24+g]=r;
    }
  }
}
