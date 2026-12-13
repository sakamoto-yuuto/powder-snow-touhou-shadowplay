// Fast CPU filter for the film's sparse, premultiplied monochrome plates.
// Consecutive constant 2x2 samples become single runs. Only live edges need lerps.
// Build with clang++ -O3 -std=c++17 -shared -static -s winter_cpu.cpp -o winter_cpu.dll
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>

using Pixel=uint32_t;
constexpr Pixel filter=1; // impossible on a premultiplied grayscale plate
struct Span { int left,right; Pixel color; };
struct Plate {
    int width,height;
    std::vector<Pixel> pixels;
    std::vector<int> rows;
    std::vector<Span> runs;
    Plate(const Pixel* src,int w,int h):width(w),height(h),pixels(src,src+w*h),rows(h+1) {
        std::vector<Pixel> state(w);
        for(int y=0;y<h;y++) {
            rows[y]=int(runs.size());
            const auto* a=src+y*w;
            const auto* b=(y+1<h?a+w:a);
            for(int x=0;x<w;x++) {
                int next=std::min(x+1,w-1);
                Pixel p=a[x];
                state[x]=(p==a[next] && p==b[x] && p==b[next]) ? p : filter;
            }
            int start=0;
            for(int x=0;x<w;) {
                const Pixel p=state[x];
                int end=x+1;
                while(end<w&&state[end]==p)++end;
                if(p!=filter && (end-x>=5 || (p==0&&end-x>2))) {
                    if(start<x)runs.push_back({start,x,filter});
                    if(p!=0)runs.push_back({x,end,p});
                    start=end;
                }
                x=end;
            }
            if(start<w)runs.push_back({start,w,filter});
        }
        rows[h]=int(runs.size());
        for(auto& p:pixels)p=(p&255u)|((p>>8)&0xff0000u);
    }
};
static inline Pixel mix(Pixel a,Pixel b,unsigned int f) {
    return ((a*(256-f)+b*f+0x800080u)>>8)&0xff00ffu;
}
struct Tap { int x,next; unsigned f; };
#define API extern "C" __declspec(dllexport)
API Plate* prepare(const Pixel *src,int w,int h) {
    if(w<1||h<1||!src)return nullptr;
    try{return new Plate(src,w,h);}catch(...){return nullptr;}
}
API void release(Plate* p){delete p;}
API void compose(const Plate* p,Pixel* dst,int dw,int dh,double x0,double y0,double sx,double sy) {
    if(!p||!dst||dw<1||dh<1||!(sx>0&&sy>0))return;
    const int w=p->width,h=p->height;
    const double ox=x0+.5*sx-.5,oy=y0+.5*sy-.5;
    auto project=[&](int x) {return std::clamp(int(std::ceil(x*sx+ox)),0,dw);};
    int lx=std::max(0,int(std::ceil(x0-.5))),rx=std::min(dw,int(std::ceil(x0+w*sx-.5)));
    int ly=std::max(0,int(std::ceil(y0-.5))),ry=std::min(dh,int(std::ceil(y0+h*sy-.5)));
    if(lx>=rx||ly>=ry)return;
    std::vector<Tap> taps(dw);
    for(int x=lx;x<rx;x++) {
        double u=std::clamp((x-ox)/sx,0.,double(w-1));
        int i=int(u);
        taps[x]={i,std::min(w-1,i+1),unsigned((u-i)*256+.5)};
    }
    for(int y=ly;y<ry;y++) {
        double v=std::clamp((y-oy)/sy,0.,double(h-1));
        int j=int(v);
        const unsigned fy=unsigned((v-j)*256+.5);
        Pixel* out=dst+y*dw;
        const auto* a=p->pixels.data()+j*w;
        const auto* b=j+1<h?a+w:a;
        for(int i=p->rows[j];i<p->rows[j+1];i++) {
            const auto& s=p->runs[i];
            const int end=s.right==w?rx:std::min(rx,project(s.right));
            const int start=s.left==0?lx:std::max(lx,project(s.left));
            if(end<=start)continue;
            if((s.color>>24)==255) {
                std::fill(out+start,out+end,s.color);
                continue;
            }
            for(int x=start;x<end;x++) {
                auto t=taps[x];
                Pixel v0=mix(a[t.x],a[t.next],t.f);
                Pixel v1=mix(b[t.x],b[t.next],t.f);
                Pixel value=mix(v0,v1,fy);
                unsigned g=(value&255)+(((out[x]&255)*(255-(value>>16))+127)/255);
                out[x]=0xff000000u+0x010101u*g;
            }
        }
    }
}
