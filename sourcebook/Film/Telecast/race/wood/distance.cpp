// Triangle-surface distances in double precision. The same tree is refit after skinning.
#include <vector>
#include <algorithm>
#include <cmath>
#include <array>
#include <cstdint>
#include <numeric>
using namespace std;
#define API extern "C" __declspec(dllexport)
using P=array<double,3>;
using Tri=array<uint32_t,3>;
static inline P operator+(P a,P b){return {a[0]+b[0],a[1]+b[1],a[2]+b[2]};}
static inline P operator-(P a,P b){return {a[0]-b[0],a[1]-b[1],a[2]-b[2]};}
static inline P operator*(P a,double d){return {a[0]*d,a[1]*d,a[2]*d};}
static inline double dot(P a,P b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];}
static inline P cross(P a,P b){return {a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]};}
static inline double norm2(P p){return dot(p,p);}
struct Box {
    P lo={1e12,1e12,1e12},hi={-1e12,-1e12,-1e12};
    void add(P p){for(int i=0;i<3;i++){lo[i]=min(lo[i],p[i]);hi[i]=max(hi[i],p[i]);}}
    void add(const Box& b){add(b.lo);add(b.hi);}
    double extent()const{return norm2(hi-lo);}
    double gap(const Box& b)const{
        double v=0.;for(int i=0;i<3;i++){double x=max(0.,max(lo[i]-b.hi[i],b.lo[i]-hi[i]));v+=x*x;}
        return v;
    }
};
struct Node {Box box;int l,r,L=-1,R=-1;};
struct BVH {
    const Tri* triangles;
    const P* points;
    vector<int> ids;
    vector<Node> nodes;
    BVH(const P* p,const Tri* t,int n):triangles(t),points(p),ids(n){
        iota(ids.begin(),ids.end(),0);vector<P> centers(n);
        for(int j=0;j<n;j++)centers[j]=p[t[j][0]]+p[t[j][1]]+p[t[j][2]];
        nodes.reserve(n);build(0,n,centers);refit(p);
    }
    int build(int a,int b,const vector<P>& c){
        int here=(int)nodes.size();nodes.push_back(Node{Box{},a,b});
        if(b-a>5){
            Box h;for(int i=a;i<b;i++)h.add(c[ids[i]]);
            auto v=h.hi-h.lo;int k=max_element(v.begin(),v.end())-v.begin();
            int m=(a+b)/2;
            nth_element(ids.begin()+a,ids.begin()+m,ids.begin()+b,[&](int l,int r){return c[l][k]<c[r][k];});
            int l=build(a,m,c),r=build(m,b,c);
            nodes[here].L=l;nodes[here].R=r;
        }
        return here;
    }
    void refit(const P* v){
        points=v;
        for(int i=(int)nodes.size()-1;i>=0;i--){
            Node& n=nodes[i];Box box;
            if(n.L>=0){box=nodes[n.L].box;box.add(nodes[n.R].box);}
            else for(int j=n.l;j<n.r;j++)for(int k:triangles[ids[j]])box.add(v[k]);
            n.box=box;
        }
    }
};
struct Result {
    double bound;
    int a=-1,b=-1;
    P x={},y={};
    void take(P p,P q,int i,int j){
        double d=norm2(p-q);
        if(d<bound){bound=d;x=p;y=q;a=i;b=j;}
    }
};
static inline double unit(double x){return max(0.,min(1.,x));}
// Orthogonal point-face projection, or segment-face crossing. Edge cases
// whose barycentrics fall outside are covered by closest edge pairs below.
static inline void face(P* a,P* b,int i,int j,bool flip,Result& res){
    P u=b[1]-b[0],v=b[2]-b[0],n=cross(u,v);
    double d=dot(n,n);
    if(d<1e-27)return;
    auto inside=[&](P p){
        P q=p-b[0];
        double e=dot(cross(q,v),n),f=dot(cross(u,q),n);
        return e>=0.&&f>=0.&&e+f<=d;
    };
    double h[3];for(int k=0;k<3;k++)h[k]=dot(a[k]-b[0],n);
    for(int k=0;k<3;k++){
        int l=(k+1)%3;
        if(h[k]*h[l]<0.){
            P p=a[k]+(a[l]-a[k])*(h[k]/(h[k]-h[l]));
            if(inside(p)){res.take(p,p,i,j);return;}
        }
        if(h[k]*h[k]>=d*res.bound)continue;
        P p=a[k]-n*(h[k]/d);
        if(inside(p)){
            if(flip)res.take(p,a[k],i,j);else res.take(a[k],p,i,j);
        }
    }
}
static inline void edges(P p,P q,P u,P v,int i,int j,Result& res){
    P w=p-q;
    double a=dot(u,u),b=dot(u,v),c=dot(v,v),d=dot(u,w),e=dot(v,w);
    double s=0.,t=0.;
    if(a<1e-24){if(c>1e-24)t=unit(e/c);}
    else if(c<1e-24)s=unit(-d/a);
    else{
        double det=a*c-b*b;
        if(det>1e-15*a*c)s=unit((b*e-c*d)/det);
        t=(e+b*s)/c;
        if(t<=0){t=0;s=unit(-d/a);}
        else if(t>=1){t=1;s=unit((b-d)/a);}
    }
    res.take(p+u*s,q+v*t,i,j);
}
static void visit(const BVH& a,const BVH& b,int i,int j,Result& r){
    const Node& A=a.nodes[i];const Node& B=b.nodes[j];
    if(A.box.gap(B.box)>=r.bound)return;
    if(A.L>=0&&(B.L<0||A.box.extent()>=B.box.extent())){
        int x=A.L,y=A.R;if(a.nodes[x].box.gap(B.box)>a.nodes[y].box.gap(B.box))swap(x,y);
        visit(a,b,x,j,r);visit(a,b,y,j,r);return;
    }
    if(B.L>=0){
        int x=B.L,y=B.R;if(A.box.gap(b.nodes[x].box)>A.box.gap(b.nodes[y].box))swap(x,y);
        visit(a,b,i,x,r);visit(a,b,i,y,r);return;
    }
    for(int s=A.l;s<A.r;s++)for(int t=B.l;t<B.r;t++){
        int x=a.ids[s],y=b.ids[t];
        P p[3],q[3];Box c,h;
        for(int k=0;k<3;k++){p[k]=a.points[a.triangles[x][k]];q[k]=b.points[b.triangles[y][k]];c.add(p[k]);h.add(q[k]);}
        if(c.gap(h)>=r.bound)continue;
        face(p,q,x,y,false,r);face(q,p,x,y,true,r);
        if(r.bound==0)return;
        for(int k=0;k<3;k++)for(int l=0;l<3;l++)
            edges(p[k],q[l],p[(k+1)%3]-p[k],q[(l+1)%3]-q[l],x,y,r);
    }
}
API BVH* create(const P* p,const Tri* t,int n){return new BVH(p,t,n);}
API void update(BVH* a,const P* v){a->refit(v);}
API void dispose(BVH* a){delete a;}
API double nearest(BVH* a,BVH* b,double limit,double* out){
    Result r{limit*limit};
    visit(*a,*b,0,0,r);
    if(r.a<0)return -1.;
    out[0]=r.a;out[1]=r.b;
    for(int k=0;k<3;k++){out[2+k]=r.x[k];out[5+k]=r.y[k];}
    return sqrt(r.bound);
}
API void skin(int n,const P* p,const uint16_t* ids,const double* weights,const double* m,P* output){
    for(int i=0;i<n;i++){
        P v={};P q=p[i];
        for(int j=i*4;j<i*4+4;j++)if(weights[j]!=0.){
            const double* matrix=m+ids[j]*12;
            for(int k=0;k<3;k++,matrix+=4)
                v[k]+=weights[j]*(matrix[0]*q[0]+matrix[1]*q[1]+matrix[2]*q[2]+matrix[3]);
        }
        output[i]=v;
    }
}
