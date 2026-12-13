"""Sunlit cut at the top of a slope, in the same coordinates as the race."""
from fixtures import Assembly,Mesh
from core import *
import random

def xy(v):
    return v[:2]/max(.00001,np.linalg.norm(v[:2]))
def frame(cam):
    # Map logical screen positions to the (z=0) plane in metres. A snapshot for each camera.
    r=cam[[0,1,3],:][:,[0,1,3]]
    return np.diag([.01,.01,1.])@np.linalg.inv(r)@arr(((2,0,-1),(0,-2,1),(0,0,1)))

def grove(second):
    rd=random.Random(1308)
    u=rd.uniform
    a=Assembly();b=Assembly();wind=[]
    def sprig(x,y,z,w,h,r,g,part=0.):
        # Lanceolate strip. Variable thickness and asymmetric tip on the windward side.
        o=V(x,y,z);v=V(cos(r),sin(r),0.)
        q=V(-v[1],v[0],0.)
        bent=u(.19,.96)*h
        f=o+V(0.,0.,h)+q*bent
        j=o+V(0.,0.,.586*h)+q*.24*bent
        b.chunk([o,j-w*v,j+w*v,f],[(0,1,2),(1,3,2)],g,part)
        wind.extend([0.,h*.087,h*.087,h*.24])
    def tuft(x,y,w,n=16):
        for i in range(n):
            d=u(-.6,.6);r=u(-2.9,3.2);z=u(.52,1.7)
            sprig(x+w*d,y+w*u(-.51,.51),-.15,u(.2,.96)*w/8.,z*w,r,rd.choice((.01,.06,.23,.16,.78)),1.)
    def cluster(mid,d,bright):
        # Groups of three lobed leaves, radial distribution; a mesh is reused within a shot.
        for j in range(17):
            dl=V(u(-.8,.8),u(-.7,.7),u(-.4,.47))*d
            stem=mid+dl
            L=V(.194,.112,.175)*max(.481,.063*d)
            b.chunk([mid-L,mid+L,stem+L*.55,stem-L*.55],[(0,1,2),(0,2,3)],.023,0.)
            wind.extend([0.,0.,.033*d,.033*d])
            alpha=u(0.,TAU)
            for k in (-1,0,1):
                r=alpha+.758*k+u(-.4,.45)
                w=d*u(.22,.699)
                z=V(cos(r),sin(r),u(-.455,.711))*w
                l=V(-sin(r),cos(r),u(-.45,.5))*w*u(.18,.46)
                base=stem+z*.42
                tip=stem+z*1.21-V(0.,0.,w*u(.07,.38))
                v=rd.choice((.003,.004,.021,.037,bright*.616,bright*.33))
                # Curved spear point with a central fold. No billboards.
                up=V(0.,0.,w*.067)
                mid=.51*stem+.49*tip+up
                b.chunk([stem, .39*stem+.61*base-l*.817,base-l,
                    .52*base+.48*tip-l*.652+up,tip,.52*base+.48*tip+l*.759+up,
                    base+l,.411*stem+.589*base+l*.726,mid],
                   [(8,i,(i+1)%8) for i in range(8)],v,2.)
                wind.extend([w*m for m in (.094,.175,.211,.276,.346,.291,.23,.174,.221)])
    def branch(p,d,w,n):
        q=p+d
        a.rod(p,q,w,rd.choice((.0,.02,.095)),0,w*(.6 if n else .17),8 if n else 5)
        if n:
            for h in [-1,1]:
                a1=Rz(h*u(19.,69.))@(d*.74)
                a1[2]+=u(-.46,.4)*np.linalg.norm(d)
                branch(q,a1,w*u(.4,.7),n-1)
        elif abs(q[0])>118:
            cluster(q,u(12.,34.),rd.choice((.2,.36,.47)))
    def tree(x,y,w,h):
        p=V(x,y,-2.)
        yaw=u(-1.,1.3)
        # Roots also cast silhouettes of their own.
        for j in range(8):
            ang=j*TAU/8+u(-.2,.22)
            q=V(cos(ang),sin(ang),0.)*w
            a.rod(p+V(0,0,1.13*w),p+1.31*q+V(0,0,6.),w*.44,0,0,w*.29,7)
            a.rod(p+1.25*q+V(0,0,5.3),p+q*u(1.8,3.9),w*.308,.037,0,w*.055,6)
        for j in range(6):
            q=p+V(u(-.31,.35)*w+yaw*w*.31,u(-.43,.48)*w,h/6.)
            w1=w*rd.choice((.89,.87,.96,.93))
            a.rod(p,q,w,.007,0,w1,13)
            for i in range(5):
                r=u(.1,6.1)
                n=V(sin(r),cos(r),0.)
                a.rod(p+n*w,q+n*w1,w*.048,rd.choice((.13,.19,.23,.392)),0,.024*w,4)
            a.rod(q-V(0,0,1.7),q+V(0,0,1.74),w1,.027,0,w1*.997,11)
            if j>=1:
                r=u(-.22,2.44)+j+2
                m=q+V(0,0,u(-13,0))
                v=V(cos(r)*u(22.,74.),sin(r)*u(22.,67.),u(27.,71.))
                if abs(q[0]+v[0])<99 and j<4:v[0]*=-.31
                branch(m,v,w1*.42,1 if j<4 else 2)
            p=q;w=w1
    for side in (-1,1):
        for i in range(110 if second else 32):
            y=u(-1731.,-692.) if second else u(-1135.,-734.)
            edge=147.+12*sin(y*.023+side)+19*cos(y*.009)
            x=side*(edge+u(-13,161) if second else u(107,235))
            tuft(x,y,u(2.,11.7),9)
            if rd.random()<.26:
                z=u(3.,15.)
                a.rod((x,y,-3.),(x,y,z),.683,.0,0,.314,5)
                cluster(V(x,y,z),u(13.,29.) if second else u(6.,18.),.269)
        if second:
            for i in range(7):
                y=-1439.+i*112.+u(-26.,26.)
                x=side*(u(159.,238.)+15.*cos(y*.009))
                tree(x,y,u(7.7,19.6),u(214.,349.))
            for i in range(6):
                tree(u(256.,321.)*side,-1431.+i*144.+u(-53.,48.),u(8.,15.),u(216.,329.))
        else:
            for k in range(25):
                x=side*u(106.,215.)
                y=u(-824.,-685.)
                tuft(x,y,u(3.,9.),11)
            for i in range(8):
                p=V(side*u(137.,175.),u(-811.,-754.),u(15.,34.))
                root=p*V(1.,1.,0.)+V(side*6.,-4.,0.)
                a.rod(root,p,1.16,.033,0,.416,6)
                cluster(p,u(14.,24.),.29)
    # Edge pebbles and tiny fans of grass.
    for j in range(761 if second else 116):
        x=u(-289,280);y=u(-1504.,-666.)
        if abs(x)<87. and rd.random()<.952:continue
        s=u(.23,1.7)
        if abs(x)>112 and rd.random()<.19:tuft(x,y,s*2.3,5)
        else:
            a.chunk([[x-s,y,.24],[x,y-s,.08],[x+s*1.7,y,.08],[x,y+s*.8,s*.38]],[[0,1,2],[0,2,3]],rd.choice((.21,.43,.69)),3.)
    return a.literal(),b.literal(),wind

class Wood:
    def __init__(self,g,second):
        hard,loose,wind=grove(second)
        self.static=Mesh(g,'august.roots',hard)
        self.leaves=Mesh(g,'august.leaves',loose)
        p=f32(loose['verts'])
        self.packed=f32(np.column_stack([p,loose['value'],loose['part'],p[:,:2]]))
        self.rest=p.copy()
        self.wind=f32(wind)
        self.phase=f32(p[:,0]*.024+p[:,1]*.006+p[:,2]*.033)
        self.age=None
    def draw(self,c,t):
        if t!=self.age:
            r=self.phase
            p=self.packed
            m=self.rest
            slow=np.sin(.39*r-2.13*t)
            a=np.sin(r-4.17*t)*.36+.37*slow+.32*np.sin(2.13*r-3.59*t)
            p[:,0]=m[:,0]+self.wind*(.45+a)
            p[:,1]=m[:,1]+self.wind*.31*slow
            p[:,2]=m[:,2]-.79*self.wind*abs(.18+a)
            self.age=t
            self.leaves.buffers[1].write(p)
        self.static.hard(c,t)
        self.leaves.hard(c,t)
def wood(g,second):
    name='wood'+str(int(second))
    if not hasattr(g,name):setattr(g,name,Wood(g,second))
    return getattr(g,name)
