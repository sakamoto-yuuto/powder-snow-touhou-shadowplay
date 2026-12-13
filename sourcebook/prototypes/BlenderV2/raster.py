import ctypes as ct
from pathlib import Path
import numpy as np,skia as k
from functools import lru_cache
base=Path(__file__).resolve().parent
import cv2
lib=ct.CDLL(str(base/'composite.dll'))
tint=lib.tint;tint.argtypes=[ct.c_void_p,ct.c_void_p,ct.c_int,ct.c_uint];tint.restype=None
splice=lib.spliceInk;splice.argtypes=[ct.c_void_p]*3+[ct.c_int];splice.restype=None
pixels={}
fn=ct.CDLL(str(base/'silhouette.dll')).cover
fn.argtypes=[ct.c_int]*5+[ct.c_void_p]*9;fn.restype=None
@lru_cache(2)
def model(name):
 with np.load(base/(name+'.npz')) as m:
  f=m['f']
  key=base/(name+'.edges.npz')
  if key.exists() and key.stat().st_mtime>(base/(name+'.npz')).stat().st_mtime:
   with np.load(key) as ed:pairs=ed['pairs'];index=ed['index']
  else:
   e=np.stack((f,f[:,[1,2,0]]),axis=-1).reshape(-1,2)
   u=np.minimum(e[:,0],e[:,1]).astype('int64')*65536+np.maximum(e[:,0],e[:,1])
   ids,index=np.unique(u,return_inverse=True)
   pairs=np.column_stack((ids>>16,ids%65536)).astype('i');index=index.astype('i')
   np.savez(key,pairs=pairs,index=index)
  return [np.ascontiguousarray(x) for x in [m['v'],m['b'],m['w'],f,pairs,index]]
class Paper:
 def __init__(self,width):
  self.width=width;self.height=width*9//16
  self.m=[model('Yuki'),model('Rina')]
  self.a=np.empty((self.height,self.width,1),np.uint8)
 def paint(self,c,role,m,vp,color,rim=None):
  mesh=self.m[role];view=np.ascontiguousarray(vp,dtype='f');M=np.ascontiguousarray(m,dtype='f')
  fn(self.width,self.height,len(mesh[0]),len(mesh[3]),len(mesh[4]),*(a.ctypes.data for a in mesh+[M,view,self.a]))
  if id(c) in pixels and pixels[id(c)].shape[1]==self.width:
   buffer=pixels[id(c)]
   if c.getTotalMatrix()[0]<0:cv2.flip(self.a,1,self.a)
   if rim is not None:
    r=max(1,round(.0045*self.width));m=cv2.dilate(self.a,np.ones((2*r+1,2*r+1),np.uint8))
    tint(buffer.ctypes.data,m.ctypes.data,self.a.size,rim)
   tint(buffer.ctypes.data,self.a.ctypes.data,self.a.size,color)
   return
  im=k.Image.fromarray(self.a,k.ColorType.kAlpha_8_ColorType,k.AlphaType.kPremul_AlphaType,copy=False)
  c.save();c.scale(1920/self.width,1920/self.width)
  if rim is not None:
   p=k.Paint(Color=rim);r=max(1,round(.0045*self.width));p.setImageFilter(k.ImageFilters.Dilate(r,r))
   c.drawImage(im,0,0,paint=p)
  c.drawImage(im,0,0,paint=k.Paint(Color=color));c.restore()
if __name__=='__main__':
 import cv2 as cv,time
 from ink3d import Actor,Renderer
 width=1280
 cpu=Paper(width);gpu=Renderer(width)
 a=np.empty((width*9//16,width,4),'uint8');c=k.Canvas(a);c.scale(width/1920,width/1920)
 for idx in range(5):
  act=Actor(idx%2,'sing8' if idx<2 else '05_02',2.07+idx*.8)
  act.lens(960,540,.52 if idx<2 else 2.27,87 if idx<2 else idx*43,0,0,act.head if idx<2 else None)
  c.drawColor(0xffffffff)
  cpu.paint(c,act.role,act.M,act.vp,0xff000000)
  bg=a.copy()
  c.drawColor(0xffffffff)
  gpu.paint(c,act.role,act.M,act.vp,0xff000000)
  print(idx,'mae',cv.absdiff(a,bg).mean(),'max',cv.absdiff(a,bg).max(),flush=True)
 cpu=Paper(1920);t=time.time()
 for n in range(80):cpu.paint(c,act.role,act.M,act.vp,0xff000000)
 print('CPU ms',12.5*(time.time()-t))
