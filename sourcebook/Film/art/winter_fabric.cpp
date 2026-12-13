// Flat translucent fabric and light bands. Draw into the compositor's own opaque
// grayscale temporary. Four vertical sub-samples with analytic horizontal coverage.
// clang++ -O3 -std=c++17 -shared -static -s winter_fabric.cpp -o winter_fabric.dll
#include <algorithm>
#include <cstdint>
#include <cmath>

struct Point {double x,y;};
struct Edge {double start,end,x,dx;};
constexpr int N=4;
inline uint32_t blend(uint32_t original, unsigned k, unsigned a) {
    return 0xff000000u+0x010101u*(((original&255u)*(255-a)+k*a+127)/255);
}

extern "C" __declspec(dllexport) void ribbon(
    uint32_t* pixels,int width,int height,const double* data,int n,
    int k,int opacity,double ox,double oy,double sx,double sy,
    int left,int top,int right,int bottom) {
    if(!pixels||!data||(n!=14&&n!=4)||width<=0||height<=0)return;
    left=std::max(left,0);right=std::min(right,width);
    top=std::max(top,0);bottom=std::min(bottom,height);
    if(top>=bottom||left>=right)return;
    Point p[14];
    for(int i=0;i<n;++i)p[i]={ox+sx*data[2*i],oy+sy*data[2*i+1]};
    Edge edges[320]; int count=0;
    auto edge=[&](Point a,Point b){
        if(a.y==b.y)return;
        if(b.y<a.y)std::swap(a,b);
        if(b.y<top||a.y>=bottom)return;
        edges[count++]={a.y,b.y,a.x,(b.x-a.x)/(b.y-a.y)};
    };
    auto cubic=[&](Point a,Point b,Point c,Point d,int steps){
        auto prev=a;
        for(int i=1;i<=steps;i++){
            double t=double(i)/steps,s=1.-t;
            double A=s*s*s,B=3*s*s*t,C=3*s*t*t,D=t*t*t;
            Point next={a.x*A+b.x*B+c.x*C+d.x*D,a.y*A+b.y*B+c.y*C+d.y*D};
            edge(prev,next);
            prev=next;
        }
    };
    if(n==4){
        for(int i=0;i<4;i++)edge(p[i],p[(i+1)%4]);
    } else {
        for(int j:{0,7}){
            cubic(p[j],p[j+1],p[j+2],p[j+3],64);
            cubic(p[j+3],p[j+4],p[j+5],p[j+6],64);
        }
        edge(p[0],p[7]);
        Point a=p[6],b=p[13],m={(a.x+b.x)*.5,(a.y+b.y)*.5+21*sy};
        Point c={(a.x+2*m.x)/3,(a.y+2*m.y)/3},d={(b.x+2*m.x)/3,(b.y+2*m.y)/3};
        cubic(a,c,d,b,20);
    }
    if(!count)return;
    std::sort(edges,edges+count,[](const Edge& a,const Edge& b){return a.start<b.start;});
    Edge active[32];int next=0,live=0;
    for(int y=top;y<bottom;y++){
        double lo[N],hi[N];
        int a=right,b=left,insideA=left,insideB=right;
        // The left and right edges of these ribbons are monotone in y except at
        // the folded hem. Keep all even/odd intervals in case the hem turns up.
        double xs[N][32];
        int nx[N]={};
        bool paired=true;
        for(int sub=0;sub<N;sub++){
            double fy=y+(sub+.5)/N;
            while(next<count&&edges[next].start<=fy){
                if(live<32)active[live++]=edges[next];
                ++next;
            }
            for(int j=0;j<live;){
                Edge const& e=active[j];
                if(e.end<=fy){active[j]=active[--live];continue;}
                double x=std::clamp(e.x+e.dx*(fy-e.start),double(left),double(right));
                int t=nx[sub]++;
                while(t&&xs[sub][t-1]>x){
                    xs[sub][t]=xs[sub][t-1];--t;
                }
                xs[sub][t]=x;
                a=std::min(a,int(x));b=std::max(b,int(std::ceil(x)));
                ++j;
            }
            if(nx[sub]==2){
                lo[sub]=xs[sub][0];hi[sub]=xs[sub][1];
                insideA=std::max(insideA,int(std::ceil(lo[sub])));
                insideB=std::min(insideB,int(hi[sub]));
            }else paired=false;
        }
        if(a>=b)continue;
        auto* dst=pixels+width*y;
        auto partial=[&](int x){
            double cover=0;
            for(int sub=0;sub<N;sub++)
                for(int j=1;j<nx[sub];j+=2)
                    cover+=std::max(0.,std::min(double(x+1),xs[sub][j])-std::max(double(x),xs[sub][j-1]));
            dst[x]=blend(dst[x],k,unsigned(cover*(opacity/double(N))+.5));
        };
        if(!paired||insideA>=insideB){
            for(int x=a;x<b;x++)partial(x);
        }else{
            for(int x=a;x<insideA;x++)partial(x);
            for(int x=insideA;x<insideB;x++)dst[x]=blend(dst[x],k,opacity);
            for(int x=insideB;x<b;x++)partial(x);
        }
    }
}
