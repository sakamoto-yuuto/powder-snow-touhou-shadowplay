"""Centimetre mesh tools. Each face has a single ink luminance and mechanical part."""
import numpy as np
from math import pi,sin,cos,hypot,sqrt,radians,atan2
I=0.;SOFT=.055;GRAPH=.18;STEEL=.48;SILVER=.78;EDGE=.94;PAPER=1.
tau=pi*2
def ry(angle):
    c,s=cos(angle),sin(angle)
    return np.array([[c,0,s],[0,1,0],[-s,0,c]])
def rx(angle):
    c,s=cos(angle),sin(angle)
    return np.array([[1,0,0],[0,c,-s],[0,s,c]])
def unit(x):
    x=np.asarray(x,float)
    return x/np.linalg.norm(x)
def bez(p0,p1,p2,p3,n):
    a,b,c,d=map(np.asarray,[p0,p1,p2,p3])
    return [(1-t)**3*a+3*t*(1-t)**2*b+3*t*t*(1-t)*c+t**3*d for t in np.linspace(0,1,n+1)]
def rndbox(x0,x1,y0,y1,r=.35,n=3):
    r=min(r,.495*(x1-x0),.495*(y1-y0))
    pts=[]
    for i,(x,y) in enumerate(((x1-r,y1-r),(x0+r,y1-r),(x0+r,y0+r),(x1-r,y0+r))):
        for t in np.linspace(i*pi/2,(i+1)*pi/2,n+1):
            pts.append((x+r*cos(t),y+r*sin(t)))
    return pts
def circle(x,y,r,n=16,r2=None):
    return [(x+r*cos(i*tau/n),y+(r if r2 is None else r2)*sin(i*tau/n)) for i in range(n)]
def area2(a,b,c):
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def ccw(pts):
    return sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(pts,pts[1:]+pts[:1]))>0
def triangulate(pts):
    work=list(range(len(pts)))
    ans=[]
    while len(work)>3:
        z=len(work)
        for i,j in enumerate(work):
            h=work[i-1];k=work[(i+1)%z]
            a,b,c=pts[h],pts[j],pts[k]
            if area2(a,b,c)<1e-9:continue
            if any(area2(a,b,pts[q])>=-1e-9 and area2(b,c,pts[q])>=-1e-9 and area2(c,a,pts[q])>=-1e-9 for q in work if q not in (h,j,k)):continue
            ans.append((h,j,k))
            work.pop(i)
            break
        else:raise ArithmeticError(('bad polygon',pts,work))
    ans.append(tuple(work))
    return ans
class Mesh:
    def __init__(self):
        self.verts=[];self.tris=[];self.val=[];self.part=[]
        self.objects=[];self.group('Cabinet')
    def group(self,name,p=0):
        if self.objects and self.objects[-1][2]==len(self.verts):self.objects.pop()
        self.objects.append([name,p,len(self.verts),len(self.tris)])
        self.pid=p
        self.lookup={}
        self.tr=None
    def transform(self,rotation,center):
        center=np.asarray(center,float)
        self.tr=(rotation,center-rotation@center)
    def face(self,points,v=I):
        idx=[]
        for p in points:
            if self.tr is not None:
                r,t=self.tr;p=r@p+t
            key=(p[0],p[1],p[2],v)
            i=self.lookup.get(key)
            if i is None:
                i=len(self.verts)
                self.lookup[key]=i
                self.verts.append(tuple(p));self.val.append(v);self.part.append(self.pid)
            idx.append(i)
        for j in range(1,len(idx)-1):
            if len({idx[0],idx[j],idx[j+1]})==3:self.tris.append((idx[0],idx[j],idx[j+1]))
    def prism(self,xy,z0,z1,v=I,*,top=None,bottom=None,sides=None,axis='z',mapfn=None,xy1=None):
        a=list(xy);b=list(xy1) if xy1 is not None else a.copy()
        assert len(a)==len(b) and z1>z0
        reversed_=not ccw(a)
        if reversed_:a.reverse();b.reverse()
        def cv(x,y,z):
            if mapfn is not None:return mapfn(x,y,z)
            return (x,y,z) if axis=='z' else (z,x,y) if axis=='x' else (y,z,x)
        aa=[cv(x,y,z0) for x,y in a];bb=[cv(x,y,z1) for x,y in b]
        for i,j,k in triangulate(a):
            self.face([aa[k],aa[j],aa[i]],v if bottom is None else bottom)
            self.face([bb[i],bb[j],bb[k]],v if top is None else top)
        for i in range(len(a)):
            j=(i+1)%len(a)
            color=v if sides is None else sides.get((len(a)-2-i)%len(a) if reversed_ else i,v)
            self.face([aa[i],aa[j],bb[j],bb[i]],color)
    def box(self,x0,x1,y0,y1,z0,z1,v=I,**kwargs):
        assert x1>x0 and y1>y0 and z1>z0,(x0,x1,y0,y1,z0,z1)
        self.prism([(x0,y0),(x1,y0),(x1,y1),(x0,y1)],z0,z1,v,**kwargs)
    def tube(self,a,b,r,v=I,n=8,r1=None,hi=None,cap=None):
        a=np.asarray(a,float);b=np.asarray(b,float)
        z=unit(b-a)
        x=unit(np.cross((0,0,1) if abs(z[2])<.95 else (0,1,0),z))
        y=np.cross(z,x)
        r1=r if r1 is None else r1
        ring=[cos(tau*i/n)*x+sin(tau*i/n)*y for i in range(n)]
        lo=[a+r*d for d in ring];up=[b+r1*d for d in ring]
        for i in range(n):
            j=(i+1)%n
            self.face([lo[i],lo[j],up[j],up[i]],hi if hi is not None and i==0 else v)
        self.face(lo[::-1],v if cap is None else cap);self.face(up,v if cap is None else cap)
    def beam(self,a,b,w,d,v=I,highlight=None,w2=None,d2=None):
        a=np.asarray(a,float);b=np.asarray(b,float)
        z=unit(b-a)
        x=unit(np.cross((0,0,1) if abs(z[2])<.995 else (0,1,0),z));y=np.cross(z,x)
        ring=[(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)]
        lo=[a+w*s*x+d*t*y for s,t in ring];up=[b+(w if w2 is None else w2)*s*x+(d if d2 is None else d2)*t*y for s,t in ring]
        for i in range(4):
            j=(i+1)%4
            self.face([lo[i],lo[j],up[j],up[i]],highlight if i==2 and highlight is not None else v)
        self.face(lo[::-1],v);self.face(up,v)
    def path(self,points,r,v=I,n=6,hi=None):
        for a,b in zip(points,points[1:]): self.tube(a,b,r,v,n,hi=hi)
    def loft(self,levels,v=I,edge=None,top=None):
        # Horizontal sections, uniform vertex counts, CCW.
        s=[[(*p,z) for p in ring] for z,ring in levels]
        for j,(a,b) in enumerate(zip(s,s[1:])):
            for i in range(len(a)):
                k=(i+1)%len(a)
                self.face((a[i],a[k],b[k],b[i]),edge.get(j,v) if edge else v)
        self.face(s[0][::-1],v);self.face(s[-1],v if top is None else top)
    def export(self,path,**meta):
        xyz=np.asarray(self.verts,'f')
        tri=np.asarray(self.tris,'uint32')
        lum=np.asarray(self.val,'f')
        part=np.asarray(self.part,'int32')
        assert np.isfinite(xyz).all()
        assert (np.ptp(lum[tri],axis=1)==0).all()
        assert (np.ptp(part[tri],axis=1)==0).all()
        a,b,c=xyz[tri].transpose(1,0,2)
        ar=np.linalg.norm(np.cross(b-a,c-a),axis=1)
        if (ar<1e-8).any():
            bad=np.where(ar<1e-8)[0]
            print('zero area',len(bad),xyz[tri[bad[:3]]])
            raise ArithmeticError('degenerate triangles')
        print('vertices/triangles',xyz.shape,tri.shape,'bounds',xyz.min(0),xyz.max(0),'groups',len(self.objects))
        names=np.array([o[0] for o in self.objects])
        ranges=np.array([o[1:] for o in self.objects],'int32')
        with path.with_suffix('.tmp').open('wb') as fp:
            np.savez_compressed(fp,verts=xyz,tris=tri,value=lum,part=part,names=names,ranges=ranges,**meta)
        path.with_suffix('.tmp').replace(path)
