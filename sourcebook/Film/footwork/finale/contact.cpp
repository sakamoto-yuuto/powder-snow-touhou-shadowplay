#include <cmath>
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <vector>
using namespace std;
struct V{
    float x,y,z;
    float& operator[](int i){return (&x)[i];}
    const float& operator[](int i) const{return (&x)[i];}
    V operator+(V v)const{return {x+v.x,y+v.y,z+v.z};}
    V operator-(V v)const{return {x-v.x,y-v.y,z-v.z};}
    V operator*(float s)const{return {x*s,y*s,z*s};}
    float operator*(V v)const{return x*v.x+y*v.y+z*v.z;}
    V cross(V v)const{return {y*v.z-z*v.y,z*v.x-x*v.z,x*v.y-y*v.x};}
};
static inline float clamp01(float x){return min(1.f,max(0.f,x));}
static inline float smooth(float a,float b,float x){float u=clamp01((x-a)/(b-a));return u*u*(3-2*u);}
static inline V xform(const float *m,V v){
    return {m[0]*v.x+m[1]*v.y+m[2]*v.z+m[3],m[4]*v.x+m[5]*v.y+m[6]*v.z+m[7],m[8]*v.x+m[9]*v.y+m[10]*v.z+m[11]};
}
extern "C" __declspec(dllexport) void deform(int n,const V* vert,const uint16_t* ids,const float* wei,const int* tags,float lip,
    const float* m,const float* aux,V* output){
    for(int i=0;i<n;i++){
        V v=vert[i];int tag=tags[i];
        if(tag==3||tag==12||tag==9||tag==7){
            float fall=(tag==7||tag==9)?1.f-smooth(58,96,v.z):1.f-smooth(111,153,v.z);
            if(tag==12)fall*=.39f;
            if(fall>0){
                float a=aux[2];
                float w=sin(v.x*.16f+v.y*.10f+v.z*.154f+a)+.28f*sin(v.x*.31f-v.z*.36f+2*a);
                v.x+=fall*aux[0]*w;v.y+=fall*aux[1]*w;
                v.z+=fall*aux[1]*.19f*cos(v.x*.27f+v.z*.22f+1.6f*a);
            }
        }
        float z=v.z-lip;
        if(lip>0&&tag==1&&v.y<0&&z<2){
            float w=smooth(1,7.7f,-v.y)*(1.f-smooth(2,5.6f,abs(v.x)));
            float j=1.f-smooth(-.33f,.09f,z),l=exp(-(z+.13f)*(z+.13f)*1.6f);
            v.z-=aux[3]*w*(j*(.66f+.48f*l)-(1-j)*.119f*l);
            v.y+=aux[3]*w*(.17f*j-.154f*l)-aux[4]*w*.293f*l;
            v.z+=aux[5]*.23f*w*l*abs(v.x);
        }
        V p={};
        for(int j=4*i;j<4*i+4;++j)if(wei[j])p=p+xform(m+12*ids[j],v)*wei[j];
        output[i]=p;
    }
}
extern "C" __declspec(dllexport) void extent(int n,const V* pos,int na,const V* axis,float* lo,float* hi){
    // SoA allows the compiler to vectorize the separating-axis reductions.
    for(int j=0;j<na;j++){
        float a=1.e8f,b=-1.e8f;V d=axis[j];
        for(int i=0;i<n;i++){
            float x=pos[i]*d;a=min(a,x);b=max(b,x);
        }
        lo[j]=a;hi[j]=b;
    }
}
struct box{
    V a={1.e6f,1.e6f,1.e6f},b={-1.e6f,-1.e6f,-1.e6f};
    void add(V v){for(int k=0;k<3;k++){a[k]=min(a[k],v[k]);b[k]=max(b[k],v[k]);}}
    void add(box v){add(v.a);add(v.b);}
    bool hits(const box& v)const{return a.x<=v.b.x&&a.y<=v.b.y&&a.z<=v.b.z&&b.x>=v.a.x&&b.y>=v.a.y&&b.z>=v.a.z;}
    float dim(int k)const{return b[k]-a[k];}
};
struct tri{int i[3];};
struct item{box b;int idx;};
struct node{box b;int l,r,c0=-1,c1=-1;};
struct tree{
    const V* p;const tri* t;int count;
    vector<item> items;vector<node> nodes;
    tree(const V* p,const tri*t,int n):p(p),t(t),count(n){}
    int build(int l,int r){
        const int in=(int)nodes.size();
        nodes.push_back(node{});box b;
        for(int k=l;k<r;k++)b.add(items[k].b);
        nodes[in].b=b;nodes[in].l=l;nodes[in].r=r;
        if(r-l>9){
            int d=0;if(b.dim(1)>b.dim(d))d=1;if(b.dim(2)>b.dim(d))d=2;
            int mid=(l+r)/2;
            nth_element(items.begin()+l,items.begin()+mid,items.begin()+r,[d](const item& a,const item& b){return a.b.a[d]+a.b.b[d]<b.b.a[d]+b.b.b[d];});
            int c0=build(l,mid),c1=build(mid,r);
            nodes[in].c0=c0;nodes[in].c1=c1;
        }
        return in;
    }
    int populate(box b){
        for(int i=0;i<count;i++){
            box s;
            for(int j=0;j<3;j++)s.add(p[t[i].i[j]]);
            if(s.hits(b))items.push_back({s,i});
        }
        if(items.empty())return -1;
        return build(0,(int)items.size());
    }
};
bool edgehit(V origin,V end,V a,V b,V c,V &h){
    V dir=end-origin,E=b-a,F=c-a,H=dir.cross(F);
    float d=E*H;
    if(abs(d)<1e-10f)return false;
    float f=1/d;
    V s=origin-a;float u=f*(s*H);
    if(u<0||u>1)return false;
    V q=s.cross(E);float v=f*(dir*q);
    if(v<0||u+v>1)return false;
    float t=f*(F*q);
    if(t<0||t>1)return false;
    h=origin+dir*t;return true;
}
struct result{
    int n=0;box faces;
    void add(V v){++n;faces.add(v);}
};
void trace(const tree& A,const tree& B,int i,int j,result& res){
    const node& a=A.nodes[i];const node& b=B.nodes[j];
    if(!a.b.hits(b.b))return;
    if(a.c0>=0&&(a.r-a.l>=b.r-b.l||b.c0<0)){
        trace(A,B,a.c0,j,res);trace(A,B,a.c1,j,res);return;
    }
    if(b.c0>=0){
        trace(A,B,i,b.c0,res);trace(A,B,i,b.c1,res);return;
    }
    for(int s=a.l;s<a.r;++s)for(int t=b.l;t<b.r;++t){
        const item& sa=A.items[s];const item& sb=B.items[t];
        if(!sa.b.hits(sb.b))continue;
        V pa[3],pb[3],h;
        for(int k=0;k<3;k++){pa[k]=A.p[A.t[sa.idx].i[k]];pb[k]=B.p[B.t[sb.idx].i[k]];}
        for(int k=0;k<3;k++){
            if(edgehit(pa[k],pa[(k+1)%3],pb[0],pb[1],pb[2],h))res.add(h);
            if(edgehit(pb[k],pb[(k+1)%3],pa[0],pa[1],pa[2],h))res.add(h);
        }
    }
}
extern "C" __declspec(dllexport) int intersections(const V* va,const tri* ta,int na,const V* vb,const tri* tb,int nb,V* lim){
    tree A(va,ta,na),B(vb,tb,nb);box b;b.a=lim[0];b.b=lim[1];
    int i=A.populate(b),j=B.populate(b);result r;
    if(i>=0&&j>=0)trace(A,B,i,j,r);
    lim[0]=r.faces.a;lim[1]=r.faces.b;return r.n;
}
