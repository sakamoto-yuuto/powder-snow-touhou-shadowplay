"""Centimetres, Z up, -Y forward. Time is always measured from the user FLV."""
import sys, json, math, os
from pathlib import Path
import numpy as np
from math import radians as rad,pi,sin,cos,sqrt
from scipy.spatial.transform import Rotation
from scipy.interpolate import PchipInterpolator
from functools import lru_cache
from types import SimpleNamespace
from bisect import bisect_right

ROOT=Path(__file__).resolve().parent.parent
for a in ('art','type','look'):
    d=str(ROOT/a)
    if d not in sys.path: sys.path.insert(0,d)
pages4=os.getenv('POWDER_QUARTO','1')=='1'
FPS=60
END=27072
TAU=2*pi
aspect=16/9
def V(*args):
    return np.asarray(args,dtype=float)
def arr(v):
    return np.asarray(v,dtype=float)
def unit(v):
    return v/max(1e-10,sqrt(v@v))
def clamp(v,a=0.,b=1.):
    return min(b,max(a,v))
def ease(v):
    v=clamp(v)
    return v*v*(3-2*v)
def step(a,b,t):
    return ease((t-a)/(b-a))
def gate(t,a,b,c,d):
    return step(a,b,t)*step(d,c,t)
def swing(v):
    v=clamp(v)
    return v*v*v*(v*(6*v-15)+10)
def arc(v):
    return sin(pi*clamp(v))
def mix(a,b,u):
    if isinstance(a,(tuple,list)):a=arr(a);b=arr(b)
    return a+(b-a)*u
@lru_cache(None)
def _timed(key):
    a=arr(key)
    return PchipInterpolator(a[:,0],a[:,1:],axis=0,extrapolate=False)
def play(t,*pairs):
    r=_timed(pairs)(clamp(t,pairs[0][0],pairs[-1][0]))
    return r if r.size>1 else float(r[0])
def eye():
    return np.eye(4)
def Rx(a):
    c=cos(rad(a));s=sin(rad(a))
    return arr(((1,0,0),(0,c,-s),(0,s,c)))
def Ry(a):
    c=cos(rad(a));s=sin(rad(a))
    return arr(((c,0,s),(0,1,0),(-s,0,c)))
def Rz(a):
    c=cos(rad(a));s=sin(rad(a))
    return arr(((c,-s,0),(s,c,0),(0,0,1)))
def rot(x=0,y=0,z=0):
    return Rz(z)@Ry(y)@Rx(x)
def mat(r=None,t=None,sc=1):
    m=np.eye(4)
    if r is not None:m[:3,:3]=r
    if t is not None:m[:3,3]=t
    if not isinstance(sc,(float,int)) or sc!=1:m[:3,:3]*=sc
    return m
def tr(x=0,y=0,z=0):
    return mat(t=(x,y,z))
def at(m,p=(0,0,0)):
    return m[:3,:3]@p +m[:3,3]
def pivot(p,r):
    return mat(r,p-r@p)
def ax(from_,to):
    a=unit(arr(from_));b=unit(arr(to))
    d=a@b
    if d<-.99998:
        n=np.eye(3)[np.argmin(abs(a))]
        return Rotation.from_rotvec(unit(np.cross(a,n))*pi).as_matrix()
    x,y,z=np.cross(a,b)
    k=arr(((0,-z,y),(z,0,-x),(-y,x,0)))
    return np.eye(3)+k+(k@k)/(1+d)
def quat(r):
    return Rotation.from_matrix(r).as_quat(scalar_first=True)
def rots(q):
    return Rotation.from_quat(q,scalar_first=True).as_matrix()
def qmix(q,p,w):
    b=q+(np.where((q*p).sum(axis=-1,keepdims=True)<0,-p,p)-q)*w
    return b/np.linalg.norm(b,axis=-1,keepdims=True)
def fnum(t):
    return min(END-1,max(0,round(t*FPS)))
def f32(a):
    return np.ascontiguousarray(a,'f4')
def project(m,p):
    p=m@np.append(p,1.)
    return p[:2]/p[3]*[.5,-.5]+.5
def camera(target,az=0,el=0,width=340,xy=(.5,.5),dist=0,roll=0,near=1.,far=6500.):
    r=Rz(az)@Rx(90+el)@Rz(roll)
    return framecam(r,arr(target),float(width),arr(xy),float(dist),near,far)
def framecam(r,c,w,xy,d,near=1.,far=6500):
    v=mat(r.T,-r.T@c)
    v[2,3]-=d if d else 2200.
    p=eye()
    p[0,0]=2/w
    p[1,1]=2*aspect/w
    p[2,2]=-2/(far-near)
    p[2,3]=-(far+near)/(far-near)
    if d:
        p[0,0]*=d;p[1,1]*=d
        p[2,2]=-(far+near)/(far-near)
        p[2,3]=-2*far*near/(far-near)
        p[3,:]=[0,0,-1,0]
    p[0]+=(2*xy[0]-1)*p[3]
    p[1]+=(1-2*xy[1])*p[3]
    return p@v
def movecam(eye,right,up,forward,vfov):
    r=np.array([right,up,-forward]).T
    return framecam(r,eye+forward*100,200*aspect*math.tan(rad(vfov/2)),(.5,.5),100,.4)
def load(name):
    with np.load(ROOT/name,allow_pickle=False) as m:
        return {k:m[k] for k in m.files}
@lru_cache(None)
def data(name):
    return load(name+'.npz')
cues=[]
for line in (ROOT/'cuts/film.txt').read_text('utf-8-sig').splitlines():
    if line.strip():
        a,b,c,d,e=line.split(None,4)
        cues.append(SimpleNamespace(i=len(cues),start=round(float(a)*FPS),name=b,panel=int(c),entry=d,note=e))
starts=[v.start for v in cues]+[END]
assert starts[0]==0 and len(set(starts))==len(starts) and starts==sorted(starts) and len(set(k.name for k in cues))==len(cues)
for k in cues:
    k.end=starts[k.i+1];k.duration=k.end-k.start;k.a=k.start/FPS;k.b=k.end/FPS
byname={c.name:c for c in cues}
def cueof(f):
    return cues[bisect_right(starts,min(END-1,max(0,f)))-1]
score=json.loads((ROOT/'music/score.json').read_text('utf8'))
curves=data('music/curves')
mouth=data('music/mouth')
def sound(t,key='swell'):
    return float(curves[key][fnum(t)])
def voice(t,who):
    i=fnum(t)
    return float(mouth[who][i]),float(mouth[who+'_round'][i])
def beat(t):
    return TAU*((t-73.87)/(60/86))
actors={'Y':'rig/Y','R':'rig/R','S':'rig/seat/Y_seat','T':'male/T','W':'costume/W','G':'summer/couture/G','B':'summer/couture/B'}
@lru_cache(None)
def rig(who):
    char='Y' if who=='S' else who
    d=data(actors[char]+'.rest')
    rest=arr(d['rest'])
    pi_=d['parents'].astype(int).tolist()
    return SimpleNamespace(rest=rest,inv=np.linalg.inv(rest),P=pi_,name=d['bone_names'].tolist(),h=rest[:,:3,3],tail=arr(d['tails']),axes=rest[:,:3,:3])
@lru_cache(None)
def seated():
    with np.load(ROOT/'rig/seat/Y_seat.npz') as m:
        return arr(m['seat_quat_wxyz']),arr(m['seat_root'])
class Pose:
    def __init__(self,who,q=None,loc=None):
        self.who=who
        self.r=rig(who)
        if q is None and who=='S':
            q,loc=seated()
        self.l=arr(loc).copy() if loc is not None else np.zeros(3)
        self.B=np.repeat(np.eye(4)[None],58,axis=0)
        if q is not None:self.B[:,:3,:3]=rots(q)
        self.jaw,self.round,self.smile=0.,0.,0.
        self.mic=None
        self.world=eye()
        self.refresh()
    def refresh(self):
        self.B[0,:3,3]=self.l
        m=self.r.rest@self.B@self.r.inv
        for j,k in enumerate(self.r.P):
            if k>=0:m[j]=m[k]@m[j]
        self.skin=m
        return self
    def set(self,b,x=0,y=0,z=0):
        self.B[b,:3,:3]=rot(x,y,z)
        return self
    def add(self,b,x=0,y=0,z=0):
        self.B[b,:3,:3]=self.B[b,:3,:3]@rot(x,y,z)
        return self
    def skinrot(self,j,r):
        p=self.r.P[j]
        base=self.r.axes[j]
        self.B[j,:3,:3]=np.linalg.inv(self.skin[p,:3,:3]@base)@r@base
        self.skin[j]=self.skin[p]@self.r.rest[j]@self.B[j]@self.r.inv[j]
    def pt(self,j,p=None):
        return at(self.skin[j],self.r.h[j] if p is None else p)
    def lip(self):
        return self.pt(5,[0.,-8.2,143.0 if self.who in 'YS' else 143.35])
    def look(self):
        return self.skin[5,:3,:3]@V(0,-1,0)
    def copy(self):
        p=Pose(self.who,self.q(),self.l)
        p.jaw,p.round,p.smile=self.jaw,self.round,self.smile
        p.world=self.world.copy()
        p.mic=None if self.mic is None else self.mic.copy()
        return p
    def q(self):
        return quat(self.B[:,:3,:3])
    def face(self,t,amount=1.):
        c='Y' if self.who=='S' else self.who
        self.jaw,self.round=voice(t,c);self.jaw*=amount
        return self
    def place(self,x=0,y=0,z=0,yaw=0):
        self.world=mat(Rz(yaw),(x,y,z))
        return self
    def blend(self,other,u,start=0,end=58):
        sl=slice(start,end)
        self.B[sl,:3,:3]=rots(qmix(self.q()[sl],other.q()[sl],u))
        if not start:self.l=mix(self.l,other.l,u)
        return self.refresh()
    def ik(self,arm,wrist,pole,orient=None,twist=0):
        # Analytical two-bone solve. The pole is a world-space point.
        s=7 if arm in (1,'L') else 14
        h=self.r.h
        sh=self.pt(s)
        a=h[s+1]-h[s];b=h[s+2]-h[s+1]
        la,lb=np.linalg.norm(a),np.linalg.norm(b)
        v=arr(wrist)-sh
        d=clamp(np.linalg.norm(v),abs(la-lb)+.05,la+lb-.015)
        v=unit(v)
        u=(d*d+la*la-lb*lb)/(2*d)
        n=arr(pole)-sh;n=unit(n-v*(n@v))
        el=sh+v*u+n*sqrt(max(0,la*la-u*u))
        end=sh+d*v
        # Use the normal of the bending plane to keep the biceps oriented.
        normal=unit(np.cross(end-el,el-sh))
        def align(j,vec,w):
            old=self.skin[j-1,:3,:3];target=unit(w)
            r=ax(old@vec,target)@old
            if j==s:
                x=r@self.r.axes[j,:,0]
                angle=math.atan2(np.dot(target,np.cross(x,normal)),x@normal)
                r=Rotation.from_rotvec(target*(angle+rad(twist))).as_matrix()@r
            self.skinrot(j,r)
        align(s,a,el-sh);align(s+1,b,end-el)
        if orient is not None:self.skinrot(s+2,orient)
        return self
    def curl(self,side,degree=10,spread=0,thumb=7):
        i=27 if side in ('L',1) else 43
        sign=1 if i==27 else -1
        self.set(i,thumb,0,sign*spread*.65).set(i+1,thumb*.4).set(i+2,thumb*.45)
        for j in range(4):
            x=(degree*(.74+.21*j) if np.ndim(degree)==0 else degree[j])
            m=i+(j+1)*3
            self.set(m,x,0,(j-1.5)*spread*sign)
            self.set(m+1,x*1.25);self.set(m+2,x*.65)
        return self
