from skeleton import P,order
from head.features import anchors
from functools import lru_cache
from pathlib import Path
from math import *
import numpy as np,moderngl as gl,skia as k
base=Path(__file__).resolve().parent
def sat(x):return min(1,max(0,x))
def sm(x):
 x=sat(x);return x*x*(3-2*x)
B={j:i for i,j in enumerate(order)}
@lru_cache(32)
def clip(name):
 with np.load(base/'motion'/(name+'.npz')) as f:
  return f['T'],f['M']
vert="""#version 330
uniform mat4 VP;
uniform mat4 bones[34];
in vec3 pos; in vec4 bonesId; in vec4 weight;
void main(){
 ivec4 j=ivec4(bonesId);
 mat4 M=bones[j.x]*weight.x+bones[j.y]*weight.y+bones[j.z]*weight.z+bones[j.w]*weight.w;
 gl_Position=VP*M*vec4(pos,1.);
}"""
frag="""#version 330
out float ink;
void main(){ink=1.;}"""
class Renderer:
 def __init__(self,width):
  ctx=self.ctx=gl.create_standalone_context()
  self.width=width;size=(width,width*9//16)
  self.prog=ctx.program(vertex_shader=vert,fragment_shader=frag)
  self.targets=ctx.framebuffer([ctx.renderbuffer(size,components=1,samples=4)])
  self.resolve=ctx.framebuffer([ctx.renderbuffer(size,components=1)])
  self.va=[]
  for name in ['Yuki','Rina']:
   with np.load(base/(name+'.npz')) as m:
    buf=ctx.buffer(np.hstack([m['v'],m['b'],m['w']]).astype('f').tobytes())
    ibuf=ctx.buffer(m['f'].tobytes())
   self.va.append(ctx.vertex_array(self.prog,[(buf,'3f 4f 4f','pos','bonesId','weight')],index_buffer=ibuf))
  self.M=np.tile(np.eye(4,dtype='f'),(len(P),1,1))
 def paint(self,c,role,m,vp,color):
  self.targets.use();self.targets.clear()
  self.M[:,:3]=m
  self.prog['bones'].write(self.M.transpose(0,2,1).tobytes())
  self.prog['VP'].write(vp.T.astype('f').tobytes())
  self.va[role].render()
  self.ctx.copy_framebuffer(self.resolve,self.targets)
  alpha=self.resolve.read(components=1,alignment=1)
  im=k.Image.frombytes(alpha,(self.width,self.width*9//16),k.ColorType.kAlpha_8_ColorType,k.AlphaType.kPremul_AlphaType,copy=False)
  c.save();c.scale(1920/self.width,1920/self.width)
  c.drawImage(im,0,0,paint=k.Paint(Color=color));c.restore()
@lru_cache(2)
def engine(width):
 from raster import Paper
 return Paper(width)
def pose(name,sec):
 T,M=clip(name);x=max(0,min(len(T)-1.0001,sec*60));i=int(x);u=x-i
 return T[i]*(1-u)+T[i+1]*u,M[i]*(1-u)+M[i+1]*u
class Actor:
 def __init__(self,role,name,sec):
  self.openness=0;self.role=role;self.name=name;self.sec=sec;self.T,self.M=pose(name,sec)
  self.head=self.T[B['Head']];self.root=self.T[0]
  self.hr=self.M[B['Head'],:,:3];self.hangle=degrees(atan2(self.hr[1,0],self.hr[0,0]))
 def sing(self,amount):
  # jaw opening in head-local space with the hinge just below the ear
  self.openness=amount;a=.078*amount;rot=np.array([[1,0,0],[0,cos(a),-sin(a)],[0,sin(a),cos(a)]])
  j=B['Jaw'];self.M[j,:,:3]=self.hr@rot;self.M[j,:,3]=self.T[j]-self.M[j,:,:3]@P['Jaw']
  return self
 def lens(self,x,y,height,angle,el=0,roll=0,target=None,lens=3.1):
  if target is None:target=np.array([*self.root[:2],.84])
  a,e,r=map(radians,(angle,el,roll))
  normal=np.array([sin(a)*cos(e),-cos(a)*cos(e),sin(e)])
  right=np.array([cos(a),sin(a),0])
  up=np.cross(normal,right)
  self.ppm=1080/height;dist=height*lens
  self.view=normal;self.up=up*cos(r)-right*sin(r);self.right=right*cos(r)+up*sin(r)
  v=np.eye(4);v[:3,:3]=np.array([self.right,-self.up,-normal]);v[:3,3]=-v[:3,:3]@target;v[2,3]+=dist
  near=.025;far=80
  self.vp=np.array([[2*lens*1080/1920,0,x/960-1,0],[0,2*lens,y/540-1,0],[0,0,(far+near)/(far-near),-2*near*far/(far-near)],[0,0,1,0]])@v
  return self
 def proj(self,point):
  v=self.vp[:,:3]@point+self.vp[:,3];return np.array([(1+v[0]/v[3])*960,(1+v[1]/v[3])*540])
 def local(self,p,bone='Head'):
  return self.T[B[bone]]+self.M[B[bone],:,:3]@p
 def draw(self,c,fg,bg,detail=0,width=1920,rim=False):
  engine(width).paint(c,self.role,self.M,self.vp,fg,bg if rim else None)
  if detail:self.accents(c,bg,detail)
 def accents(self,c,bg,detail):
  # Negative-space embroidery anchored to facial landmarks on the visible side.
  normal=self.view@self.hr
  profile=abs(normal[0]);near=1 if normal[0]>0 else -1;face=-normal[1]
  if face<-.47:return
  w=detail*sm((face+.47)/.4)*sm((self.ppm-605)/700)
  if w<.01:return
  def mark(a=1,weight=0):
   q=k.Paint(Color=(bg&0xffffff)|(round(255*min(w*a,1))<<24),AntiAlias=True)
   if weight:q.setStyle(k.Paint.kStroke_Style);q.setStrokeCap(k.Paint.kRound_Cap);q.setStrokeWidth(max(.8,weight*self.ppm*.001))
   return q
  def pt(x,y,z):return self.proj(self.local(np.array((near*x,y,z))*.001))
  def curve(path,width,alpha=1):
   p=k.Path();p.moveTo(*pt(*path[0]));p.cubicTo(*pt(*path[1]),*pt(*path[2]),*pt(*path[3]));c.drawPath(p,mark(alpha,width))
  side=sm((profile-.3)/.4)
  if side>.012:
   if not self.role:
    curve([(82,-6,11),(104,-24,58),(71,-32,122),(4,-28,133)],6.4,side)
    curve([(79,-3,27),(94,-15,49),(74,-18,109),(23,-16,128)],1.1,side)
   else:
    curve([(78,-17,21),(78,-8,48),(46,44,55),(25,79,70)],2,side)
    curve([(76,-15,31),(78,-1,61),(59,25,59),(37,56,67)],.85,side)
    curve([(58,73,79),(73,99,93),(61,120,87),(46,137,40)],3.6,side)
   curve([(78,3,-18),(81,14,17),(80,-10,24),(79,-16,-8)],1.65,side)
   curve([(80,-5,5),(80,6,3),(82,-3,-6),(82,-5,-10)],1.05,side)
   point=self.proj(self.local(anchors(self.role)['ear']*np.array([near,1.,1.])))
   R=self.ppm*.001
   c.drawCircle(*point,3.35*R,mark(side))
   end=point+np.array([3.57*sin(4.1*self.sec),22])*R
   c.drawLine(*point,*end,mark(side,1.15))
   c.drawCircle(*end,R*(9.1 if self.role else 12.3),mark(side,2.16))
   c.drawCircle(*end,R*5.7,mark(side,1.33))
  if face<-.23:return
  alpha=sm((face+.23)/.21)
  for sign in ([1] if profile>.6 else [1,-1]):
   a=alpha*(1 if sign==1 else sm((.6-profile)/.22))
   def eye(x,y,z):return pt(x*sign,y,z)
   p=k.Path();p.moveTo(*eye(20,-109,-10));p.cubicTo(*eye(27,-110,-12),*eye(41,-102,-15),*eye(55,-86,-1))
   p.cubicTo(*eye(43,-101,-8),*eye(39,-105,-7),*eye(20,-109,-10));p.close();c.drawPath(p,mark(a))
   for u in (0,4):
    c.drawLine(*eye(44+u,-99+u,-9+u*.75),*eye(54+u,-89+u,-10+u),mark(a,1.4))
  if self.openness>.05 and side>.01:
   o=self.openness
   path=k.Path();path.moveTo(*pt(0,-114,-61))
   path.cubicTo(*pt(13,-108,-62),*pt(20,-102,-62),*pt(20,-97,-63))
   path.quadTo(*pt(16,-104,-63-5*o),*pt(3,-110,-63-8*o));path.close()
   c.drawPath(path,mark(side*sm(o*3)))
  if self.name.startswith('sing') and self.M[B['Grip']].any():
   m=self.local([-.067,-.005,.108],'Grip')
   v=self.M[B['Grip'],:,:3];n=v[:,2];axis=np.cross(n,self.view);axis/=max(1e-5,np.linalg.norm(axis))
   for y,d in [(-.025,.019),(-.032,.019),(-.134,.014)]:
    c.drawLine(*self.proj(m+n*y+axis*d),*self.proj(m+n*y-axis*d),mark(.98,1.8))
if __name__=='__main__':
 import cv2 as cv,time
 a=np.empty((540,960,4),dtype='uint8');c=k.Canvas(a);c.scale(.5,.5)
 for q in range(2):
  grid=np.zeros((4*240,3*426,3),np.uint8)
  for j in range(12):
   mode=['sing2','sing4','05_02','05_17'][j//3]
   u=Actor(j%2,mode,[1.94,3.07,5.77,4.1,6.79,8.07,3.3,5.2,6.01,3.98,5.04,6.18][j])
   c.drawColor(0xffffffff)
   if q==0:u.lens(960,540,.435,u.hangle+(-1)**j*(90-6*(j%3)),0,0,u.head-[0,0,.034],4.55)
   else:u.lens(960,540,2.19,[-86,20,72][j%3],4)
   u.sing(.86).draw(c,0xff000000,0xffffffff,1,width=960)
   y,x=divmod(j,3);grid[y*240:y*240+240,x*426:x*426+426]=cv.resize(a[:,:,:3],(426,240),interpolation=cv.INTER_AREA)
  cv.imwrite('fitting%d.jpg'%q,grid,[1,96])
 t=time.time();c.scale(.5,.5)
 for i in range(80):
  c.drawColor(0xffffffff);u.draw(c,0xff000000,0xffffffff,1)
 print('ms per subject',round((time.time()-t)*12.5,2))
