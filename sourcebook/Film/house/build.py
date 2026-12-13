"""A proscenium and raked stalls, centimetres in the film's camera frame."""
from pathlib import Path
from math import pi,cos,sin,sqrt,radians
import numpy as np
from functools import lru_cache
import os

here=Path(__file__).resolve().parent
V=np.asarray
Z=V((0.,0.,1.))
TAU=2*pi
names=['Apron steps','Apron trim','Ivory wings','Ebony and inlay','Festoon',
       'Proscenium truss','Ceiling oculus','Aisle lights',
       'Front seats','Middle seats','Back seats','Front audience',
       'Middle audience','Back audience','Upper circle','Rear arch']

@lru_cache(None)
def bridge(n,m,loop=True,cover=False):
    i=np.arange(n-1)
    j=np.arange(m if loop else m-1)
    a=(i[:,None]*m+j).ravel()
    b=(i[:,None]*m+(j+1)%m).ravel()
    tri=np.vstack([np.column_stack((a,b,b+m)),np.column_stack((a,b+m,a+m))])
    if cover:
        j=np.arange(1,m-1)
        cap=np.column_stack((j*0,j+1,j))
        tri=np.vstack([tri,cap,cap[:,::-1]+(n-1)*m])
    return tri.astype('i4')

def unit(v):
    v=V(v,float)
    return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-10)

@lru_cache(None)
def circle(n):
    t=np.arange(n)*TAU/n
    return np.column_stack([np.cos(t),np.sin(t)])

def axes(angle):
    c,s=cos(angle),sin(angle)
    return V(((c,s,0),(-s,c,0),(0,0,1)))

class Mesh:
    def __init__(self):
        self.xyz=[]; self.index=[]; self.gray=[]; self.n=0
        self.loc=np.zeros(3); self.basis=np.eye(3)
    def place(self,loc,theta):
        self.loc=V(loc); self.basis=axes(theta)
        return self
    def add(self,verts,tris,gray):
        p=V(verts,float).reshape(-1,3)
        self.xyz.append(p@self.basis+self.loc)
        self.index.append(tris+self.n)
        self.gray.append(np.full(len(p),gray,'f4'))
        self.n+=len(p)
    def strips(self,p,gray=1.,loop=False,cap=False):
        a=V(p,float)
        self.add(a,bridge(*a.shape[:2],loop,cap),gray)
    def box(self,c,size,gray=0.):
        u,v,w=V(size)*.5
        p=V([(-u,-v),(u,-v),(u,v),(-u,v)])
        self.strips(V([np.column_stack([p,np.full(4,a)]) for a in (-w,w)])+c,gray,True,True)
    def pipe(self,path,r=1.,gray=1.,n=6):
        p=V(path,float)
        if len(p)==2:
            d=p[1]-p[0]
            a=unit(np.cross(d,np.eye(3)[np.argmin(abs(d))]))
            b=unit(np.cross(d,a))
            fl=circle(n)@V([a,b])
            self.strips(p[:,None,:]+fl*np.broadcast_to(r,2)[:,None,None],gray,True,True)
            return
        t=unit(np.gradient(p,axis=0))
        h=np.eye(3)[np.max(abs(t),axis=0).argmin()]
        a=unit(np.cross(t,h))
        b=np.cross(t,a)
        fl=circle(n)@np.stack((a,b),axis=1)
        self.strips(p[:,None,:]+fl*np.broadcast_to(r,len(p))[:,None,None],gray,True)
    def body(self,profile,n=10,gray=0.,open=False):
        # Each row is (centre x, centre y, height, transverse radius, depth).
        p=V(profile,float)
        v=np.zeros((len(p),n,3))
        v[:,:,:2]=circle(n)[None,:,:]*p[:,None,3:5]
        self.strips(v+p[:,None,:3],gray,True,not open)
    def plate(self,path,u,v,gray=0.):
        # rectangular extrusion with arbitrary axis-aligned offsets
        p=V(path);u=V(u);v=V(v)
        self.strips(p[:,None,:]+np.stack([-u-v,u-v,u+v,-u+v]),gray,True,True)
chunks=[Mesh() for _ in names]
def vector(x,y,z):
    return np.stack(np.broadcast_arrays(x,y,z),axis=-1)

def stairs():
    m,trim=chunks[:2]
    # Rising lip of a curved apron. Only fascia and nosing, so the main floor stays clear.
    for i in range(5):
        x=np.linspace(-610-i*22,610+i*22,91)
        z=-16*i
        y=-178-32*i+42*(x/max(x))**2
        p=vector(x,y,z)
        m.plate(p+[0,1.4,-8],(0,1,0),(0,0,7.98))
        # Removable central segment keeps a back-lit figure separated from the step lines.
        for slab,curve in ((m,p[:41]),(trim,p[40:51]),(m,p[50:])):
            slab.plate(curve+[0,-.65,-1.3],(0,2.1,0),(0,0,1.3),1.)
        if i in (0,4):
            trim.plate(p+[0,0,-5.55],(0,.5,0),(0,0,.54),.86)
        for s in (-1,1):
            xx=s*max(x);yy=y[-1]
            m.plate([[xx,yy,z-7.8],[xx,155,z-7.8]],(1,0,0),(0,0,7.8),.03)
            m.plate([[xx,yy,z-1.3],[xx,155,z-1.3]],(2.,0,0),(0,0,1.3),.88)
            for j in range(4):
                for k in range(3):
                    x0=s*(max(x)-13-21*j-3.5*k)
                    y0=-178-32*i+42*(x0/max(x))**2
                    trim.box((x0,y0-.25,z-10),(1.6,1.4,7-1.4*k),1.)
    # Narrow returns mark the junction of the wings and grand stairs.
    for s in (-1,1):
        for dy in (0,7):
            trim.pipe([(s*389,265+dy,0),(s*568,-81+dy,0),(s*602,-127+dy,0)],1.1,.8)

def wings():
    # Upright reeds sweep forward along two flanks, echoing seven keys per octave.
    m,b=chunks[2:4]
    for s in (-1,1):
        for i,h in enumerate([133,177,198,262,300,316,358,412,458,498,550,605]):
            theta=radians(s*(13+i*3.6))
            x=443+42*i-0.84*i**2
            y=341-20*i-2.15*i*i
            m.place([s*x,y,0],theta)
            b.place([s*x,y,0],theta)
            w=38.+1.27*i
            m.box((0,2,h/2),(w,23,h))
            m.box((0,-10,h/2),(w*.96,1.45,h),1.)
            m.box((s*(w/2-.7),.6,h-.8),(2.1,25,2),.87)
            b.box((0,-11.7,h-6.3),(w,1.05,1.8),0.)
            b.box((0,-11.7,9.8),(w,1.05,4.5),0.)
            # A foil strip on the far face remains visible from a balcony.
            b.box((s*w/2,11,h/2),(1.7,2.2,h),.76)
            if i%7 not in (2,6):
                a=s*(w*.54)
                b.box((a,-23,h*.667),(w*.52,29,h*.664))
                b.box((a,-38.1,h*.668),(w*.54,1.2,2.),.84)
                b.box((a,-38.1,h-8.9),(w*.54,1.2,1.1),.9)
                b.box((a+s*w*.248,-37.8,h*.668),(1.1,1.5,h*.66),.77)
            if i in (7,11):
                b.box((0,-4,h+10),(3,3,20),1.)
                b.body([(0,-4,h+17,.65,.65),(0,-4,h+27,6,6),(0,-4,h+38,.5,.5)],8,1.)
    # Double arch behind the singers, with an unobstructed centre.
    m=chunks[15]; t=np.linspace(0,pi,137)
    for i,r in enumerate((316,325)):
        m.pipe(vector(r*np.cos(t),410,r*np.sin(t)),(2.6,.8)[i],(1.,.77)[i],8)
    for i in range(17):
        a=pi*i/16
        e=V((cos(a),0,sin(a)))
        m.pipe([e*329+[0,410,0],e*(351 if i%4==0 else 338)+[0,410,0]],1.7,1.,6)
    # Draped pelmet, three scalloped swags with fine piping.
    m=chunks[4]
    for j,(l,r,h) in enumerate([(-823,-331,489),(-331,331,515),(331,823,489)]):
        t=np.linspace(0,1,121)
        x=l+(r-l)*t
        y=340+31*np.sin(pi*t)+5*np.sin(12*pi*t)
        z=h+103*(2*t-1)**2
        m.strips(np.stack([vector(x,y,z),vector(x,y,730)],1),0.)
        for i in range(3):
            m.pipe(vector(x,y-1,z+4+i*19*np.sin(pi*t)**.66),1.68 if i==0 else .75,1. if i==0 else .53,5)
        for a in (.065,.1,.905,.927):
            m.pipe([[l+(r-l)*a,323,h+94],[l+(r-l)*a*.77,323,700]],.72,.56)
    for x in (-331,331):
        m.body([(x,315,545,4,4),(x,315,580,1,1),(x,315,589,7,7),(x,315,603,2,2)],8,.88)

def save():
    ps=[];ts=[];parts=[];vals=[];ranges=[];nv=nt=0
    for k,m in enumerate(chunks):
        assert m.n,k
        p=np.concatenate(m.xyz).astype('f4')
        tri=np.concatenate(m.index).astype('u4')
        ranges.append((k,nv,nt))
        ps.append(p);ts.append(tri+nv)
        nv+=m.n;nt+=len(tri)
        parts.append(np.full(m.n,k,'i4'))
        vals.append(np.concatenate(m.gray))
        print(k,names[k],m.n,len(tri),flush=True)
    # Four fixed inks. The lens faces and stage ornaments stay white.
    value=V([0.,.38,.71,1.],'f4')[np.digitize(np.concatenate(vals),[.2,.55,.815])]
    out=here/'working.npz'
    np.savez_compressed(out,verts=np.concatenate(ps),tris=np.concatenate(ts),part=np.concatenate(parts),
        value=value,inverse=1-value,uv=np.full((nv,2),-1.,'f4'),names=V(names),ranges=V(ranges,'i4'),
        units='cm',up=V((0,0,1)),front=V((0,-1,0)))
    os.replace(out,here/'theatre.npz')
    print(nv,nt)


def ceiling():
    # The lower proscenium arc and a raised oculus are independent.
    for k,(cx,cy,rx,ry,height,N) in enumerate([(0,-113,704,473,472,64),(0,-102,494,339,552,40)]):
        m=chunks[5+k]
        def ring(t,dr=0,dz=0):
            return vector(cx+(rx+dr)*np.sin(t),cy-(ry+dr)*np.cos(t),height+dz+16*np.cos(t))
        t=np.linspace(0,TAU,257)
        # Delicate truss and a bright trim around the slotted lamp wells.
        for dr,dz,r,g in [(0,20,1.4,.77),(0,0,2.9,1.),(-24,0,1.35,.78),(20,0,.85,.96)]:
            m.pipe(ring(t,dr,dz),r,g,6)
        for j in range(N):
            a=j*TAU/N
            if j%4==0:m.pipe([ring(a),ring(a+TAU/(2*N),0,20),ring(a+TAU/N)],.82,.76,4)
            if j%2==0:
                m.pipe([ring(a,-21),ring(a,20)],1.42,.94)
            if j%16==0:
                m.pipe([ring(a,0,20),ring(a,0,432)],.58,.71)
            # Dark lamp bodies, white lenses and metal collars.
            p=ring(a+pi/N,0,-16)
            d=unit(V([-.38*sin(a),.14*cos(a)-.9,-.85]))
            rr=10.8 if k==0 else 8.9
            m.pipe([p-d*10,p+d*6],(rr*.73,rr+1.25),0.,12)
            m.pipe([p+d*6.2,p+d*8.3],rr+1.14,.35,12)
            m.pipe([p+d*8.35,p+d*11],rr+.24,0.,12)
            m.pipe([p+d*11.12,p+d*13],rr*.9,1.,12)
    m=chunks[14]
    # Most of the rear wall stays dark. Two gallery lips wrap the deep house.
    a=np.linspace(-pi*.517,pi*.517,201)
    def balcony(t,r,z):return vector(r*np.sin(t),-708-r*1.15*np.cos(t),z)
    for i,(radius,base) in enumerate([(1070,215),(1188,387)]):
        p=balcony(a,radius,base)
        m.strips(np.stack([p,p+[0,0,72]],1),0.)
        for j,r in enumerate((0,11,64,72)):
            m.pipe(balcony(a,radius-1.8,base+r),(2.25,.9,1.1,2.77)[j],1. if j in (0,3) else .62)
        for j,t in enumerate(np.arange(-45,46)*pi/89):
            q=balcony(t,radius-2.5,base+39)
            if j%5==0:
                m.pipe([q+[0,0,-25],q+[0,0,21]],2.,.83)
            else:
                m.pipe([q+[0,0,-3.4],q+[0,0,3.4]],(1.3,2.9),.91,6)
        for side in (-1,1):
            for z in (0,10,72):
                m.pipe([[side*radius,-706,base+z],[side*(radius-88),-230,base+z],[side*(radius-130),-60,base+z+30]],1.95 if z!=10 else .96,.85)


def chair(m):
    # Carved upholstered back. The crested top has a two-sided integrated welt.
    outline=V([(-20,22),(-24,75),(-22.8,81),(-19,84),(-11,86),(0,87),
               (11,86),(19,84),(22.8,81),(24,75),(20,22)])
    p=vector(outline[:,0],-14-.096*(outline[:,1]-22),outline[:,1])
    m.strips(np.stack((p,p-[0,6,0])),0.,True,True)
    for q in [p,p-[0,6,0]]:
        m.pipe(q+[0,0,.15],[.18,.47,.56,.65,.67,.69,.67,.65,.56,.47,.18],.85,4)
    m.strips(np.stack([p[1:-1]+[0,0,.2],p[1:-1]-[0,6,-.2]]),.42)
    m.box((0,1.8,40.),(44,39.,9.))
    m.box((0,21.4,43.6),(43,.9,1.1),.65)
    for s in [-1,1]:
        m.box((s*25,1.1,59.8),(4.2,40,6.))
        m.box((s*25,1.1,62.9),(4.1,40,.84),.61)
        m.box((s*24.2,9.,29.),(3.8,6.,57.98))
        m.box((s*24.2,12.08,30.),(1.1,.9,45),.38)
    m.box((0,0,20.),(26,5.4,36.))

def patron(m,rng):
    # Shoulder, jaw, nose, nape, crown and hair. All outlines move with the geometry.
    h=rng.uniform(-7.5,7.7)
    s=rng.uniform(.85,1.08); x=rng.uniform(-3.7,3.7); y=rng.uniform(-6.1,5.7)
    top=126+h; a=top-29
    w=22.35*s
    cy=y-1
    m.body([(0,0,45,16*s,10),(x*.46,cy*.45,a-17,w-.8,11),(x*.62,cy*.64,a-7,w,9.4),
        (x*.72,cy*.71,a-3,w-4,8.8),(x,cy,a,6.4,6.3),
        (x,y,a+10,5.8,6.0)],10)
    # Lapel and upper shoulder accents, turned independently on the two sides.
    for d in (-1,1):
        m.pipe([[x*.46+d*(w-.65),cy*.64,a-15],[x*.62+d*(w+.12),cy*.64,a-7],
               [x*.72+d*(w-4),cy*.71,a-2.9],[x+d*5,cy,a+.25]],
               [.12,.81,1.03,.61],rng.uniform(.64,.98),4)
    if rng.uniform()<.72:
        m.body([(x,cy,a-1,9,8.1),(x,cy,a+.1,7.8,7.3)],8,.79,True)
    long=rng.uniform()<.32
    w=rng.uniform(8.4,10.1)+1.24*long
    dy=rng.uniform(-1.2,1.7); drift=rng.uniform(-2.,2.)
    # Shape the neck above the coat. Alternating cuts preserve the gaps at the jaw.
    m.body([(x,y+(0 if long else 4),a+5.6-10*long,w*(.94 if long else .45),10. if long else 4.7),
            (x,y,a+12,w-.8,10.4),(x+drift*.4,y+dy,a+18,w,11.55),
            (x+drift*.86,y+dy,a+23,.90*w,10.4),(x+drift,y+dy,a+26.7,w*.69,7.9),
            (x+drift,y+dy,a+28.6,w*.4,5.6),(x+drift,y+dy,a+29.4,1.2,1.4)],10)
    hx=x+drift
    if rng.uniform()<.79:
        m.body([(x,y+8,a+9,1.9,1.4),(x+drift,y+10.75,a+12,2.35,3.7),
                (x+drift,y+8.5,a+16,1.2,1.4)],5)
    tint=rng.uniform(.83,1.)
    arc=np.linspace(pi,0,13)
    jitter=sin((h+w)*6)
    crown=vector(hx+np.cos(arc)*w*(1+.11*jitter*np.sin(arc))-.55*drift*(1.-np.sin(arc)), 
                 y+dy,a+18+11.62*np.sin(arc)+.56*np.cos(arc)*jitter)
    m.pipe(crown,.56+.61*np.sin(arc),tint,5)
    for d in (-1.,1.):
        if not long:
            # Earlobes curl away from the jaw.
            q=x+drift*.4+w*d
            m.pipe([[q-.7*d,y,a+11],[q+1.4*d,y,a+13],[q+1.52*d,y,a+15.7],[q+d*.27,y,a+16.87],[q,y,a+18.46]],[.21,.48,.66,.63,.49],.86,4)
            m.pipe([[x+d*w*.96,y+dy,a+12],[x+d*w*.7,y+dy,a+8],[x+4.8*d,y,a+6.3]],
                   [.24,.44,.24],.69,4)
        else:
            q=hx+w*d
            m.pipe([[q-.6*drift,y+dy,a+18.08],[x+d*(w-.85),y+dy,a+10],
                  [x+d*w,y,a+4],[x+d*(w+2.4+jitter),y-2,a-5]],[.62,.72,.64,.16],.96,4)
    if jitter>.21:
        d=1 if h>0 else -1
        m.pipe([[hx+1.2*d,y,a+29.4],[hx+4.6*d,y,a+30.65],[hx+7.3*d,y,a+30.1]],[.7,.57,.12],.92,4)
    if long and rng.uniform()<.48:
        z=a+16
        m.body([(hx,y-10,z-6,2.4,3),(hx,y-10,z,5.4,6.1),(hx,y-10,z+5.1,2.1,3)],8)

def house():
    rng=np.random.default_rng(181208)
    aisle=chunks[7]
    seatcount=people=0
    for row in range(14):
        y=-460-90*row;z=9*row-72;rad=1230+90*row
        group=min(2,row//5)
        for sign in (-1,1):
            # The central corridor stays clear, including the lateral fixtures.
            p=V([sign*109.8,y,z+.45])
            aisle.plate([p+[0,-39,4],p+[0,39,-4]],(1.27,0,0),(0,0,.54),.9)
            aisle.body([(p[0],y,z,.86,.86),(p[0],y,z+4.,2.8,2.8)],8,1.)
            for seat in range(7+int(row*.75)):
                u=sign*(142+58*seat+2*(row%2)+73*(seat>=8))
                t=u/rad
                x=rad*sin(t)
                pos=V([x,y+rad*(1-cos(t)),z])
                chair(chunks[8+group].place(pos,t))
                seatcount+=1
                if rng.uniform()>.08 and ((row+seat+sign)%21 or row>1):
                    patron(chunks[11+group].place(pos,t+rng.uniform(-.24,.24)),rng)
                    people+=1
    print('Capacity',seatcount,'Occupied',people)
if __name__=='__main__':
    stairs()
    wings()
    ceiling()
    house()
    save()
