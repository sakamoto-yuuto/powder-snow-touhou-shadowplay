#include <cstdint>
using Byte=unsigned char;
extern "C" __declspec(dllexport) void tint(unsigned* dst,const Byte* a,int count,unsigned color){
 for(int i=0;i<count;++i){
  unsigned u=a[i];
  if(u==0)continue;
  if(u==255){dst[i]=color;continue;}
  auto bg=dst[i];auto v=255-u;
  unsigned rb=((bg&0xff00ff)*v+(color&0xff00ff)*u+0x800080);
  unsigned g=((bg&0xff00)*v+(color&0xff00)*u+0x8000);
  dst[i]=0xff000000|(((rb+((rb>>8)&0xff00ff))>>8)&0xff00ff)|(((g+((g>>8)&0xff00))>>8)&0xff00);
 }
}
extern "C" __declspec(dllexport) void spliceInk(unsigned* dst,const unsigned* a,const unsigned* src,int n){
 for(int i=0;i<n;++i){
  unsigned u=a[i]&255;if(!u)continue;
  if(u==255){dst[i]=src[i];continue;}
  auto bg=dst[i];auto color=src[i];auto v=255-u;
  unsigned rb=((bg&0xff00ff)*v+(color&0xff00ff)*u+0x800080);
  unsigned g=((bg&0xff00)*v+(color&0xff00)*u+0x8000);
  dst[i]=0xff000000|(((rb+((rb>>8)&0xff00ff))>>8)&0xff00ff)|(((g+((g>>8)&0xff00))>>8)&0xff00);
 }
}
