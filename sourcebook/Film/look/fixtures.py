"""Shot props. Geometry is in the same centimetre coordinates as the instruments."""
from gpu import *
class Assembly:
    def __init__(self):
        self.v=[];self.i=[];self.n=0;self.b=[];self.s=[]
    def chunk(self,v,i,ink=0,tag=0):
        self.v.append(arr(v));self.i.append(np.asarray(i,'i4')+self.n);n=len(v)
        self.n+=n;self.b.extend([ink]*n);self.s.extend([tag]*n)
    def rod(self,a,b,r=1,ink=0,tag=0,rend=None,facets=18):
        a,b=arr(a),arr(b);ray=b-a
        u=unit(np.cross(ray,np.eye(3)[np.argmin(abs(ray))]))
        v=unit(np.cross(ray,u)); t=np.arange(facets)*TAU/facets
        w=np.cos(t[:,None])*u+np.sin(t[:,None])*v
        k=facets;h=[]
        for j in range(k):
            l=(j+1)%k
            h.extend([[j,l,l+k],[j,l+k,j+k],[k*2,l,j],[k*2+1,j+k,l+k]])
        self.chunk(np.vstack((a+r*w,b+(rend if rend is not None else r)*w,a,b)),h,ink,tag)
        return self
    def box(self,c,sz,ink=0,tag=0,rot=np.eye(3)):
        s=arr(sz)/2
        v=np.array([(x,y,z) for z in [-1,1] for y in [-1,1] for x in [-1,1]])*s@rot.T+arr(c)
        tr=[]
        for a,b,c,d in [(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)]:
            tr.extend(((a,b,c),(a,c,d)))
        self.chunk(v,tr,ink,tag)
        return self
    def cable(self,points,r=.22,ink=0,tag=0):
        k=np.arange(len(points))
        if len(k)>2:
            from scipy.interpolate import CubicSpline
            points=CubicSpline(k,points,bc_type='natural')(np.linspace(0,len(points)-1,len(points)*7))
        for a,b in zip(points[:-1],points[1:]): self.rod(a,b,r,ink,tag,facets=8)
        return self
    def literal(self):
        return dict(verts=np.concatenate(self.v),tris=np.concatenate(self.i),value=self.b,part=self.s)
def swingarm():
    m=data('depart/fixed')
    a,b=V(44.,-11.,87.),m['clip']
    S=Assembly(); v=unit(a-b);r=m['axis']
    S.rod(a-v*.35,b,.64).rod(a+v*.2,a+v*13,1.08).rod(a+v*10,a+v*12,.99,1)
    S.rod(a+v*12,a+v*18,1.32).rod(a,a-2*v,.71,1)
    S.rod(a+V(0,0,-13),a,1.16).rod(a+V(0,0,-14),a+V(0,0,-12.22),1.48)
    S.rod(a-V(0,0,12),a-V(0,0,11.31),1.22,1)
    S.rod(a-V(0,2.35,0),a+V(0,2.12,0),2.11)
    S.rod(a-V(0,2.43,0),a+V(0,2.26,0),1.26,.9)
    S.rod(a-V(0,2.55,0),a+V(0,2.41,0),1)
    S.rod(a+V(0,0,-10.5),a+V(0,0,-28),1.02)
    S.rod(b+v*8,b+v*6.7,.9)
    S.rod(b-.87*r,b+.9*r,1.69).rod(b+v*3,b+v*4,.7,1)
    S.cable([b+[1,0,0],b+[7,-1,-3],a+[-13,5,-2],a+[0,1,-2],a+[2,3,-12],a+[1,2,-25]],.143)
    return S
def stand():
    s=Assembly()
    s.rod((0,0,0),(0,0,1.4),13,rend=10).rod((0,0,1.4),(0,0,2.7),7,rend=4)
    s.rod((0,0,2),(0,0,100),1.13).rod((0,0,96),(0,0,101),1.42)
    s.rod((0,0,96.5),(0,0,97.2),1.55,.95).rod((0,0,101),(0,0,138),.77)
    s.rod((0,-2,138),(0,2,138),1.8).rod((0,-.5,138),(0,1.5,138),1.94,.8)
    s.cable([(0,1,138),(-4,0,134),(0,2,123),(1.5,1,103),(0,2,70),(1.4,1,27),(4.5,2,5),(13,5,.3),(40,4,.25),(65,12,.25),(102,3,.3)],.22)
    return s
def studio():
    s=Assembly()
    s.rod((0,0,-.01),(0,0,15.5),.91).rod((0,0,7.1),(0,0,7.85),1,.93)
    s.rod((0,-3.78,16),(0,2.4,16),1.54).rod((0,-2.9,16),(0,-4.6,16),1.33,1)
    s.box([0,0,4],(8,5,1.5));s.box([0,0,3.2],(8.1,5.3,.35),.85)
    s.box([0,.2,9],(12,11,8));s.rod((0,-5.1,9),(0,-9.6,9),3.4,rend=4.1)
    s.rod((0,-9.6,9),(0,-10,9),3.99,1)
    s.rod((0,-10,9),(0,-14,9),4.26,rend=5.2)
    for i in range(3):
        r=Rz(i*120-11)@V(0,9,0)
        s.rod([0,0,2],r+[0,0,-32],.83,rend=.55)
    return s
def getprop(g,n,factory):
    if n not in g.model:g.model[n]=Mesh(g,n,factory().literal())
    return g.model[n]
def grand(g,t,cam,m=None,hide=0,boom=True,rodmic=True):
    if m is not None:cam=cam@m
    g.objdraw('piano',cam,t,hide=hide)
    if boom:
        getprop(g,'boom',swingarm).hard(cam,t)
        if rodmic:
            g.objdraw('mic',cam,t,data('depart/fixed')['mic'])
def pedestal(g,t,cam,offset):
    getprop(g,'pole',stand).hard(cam@offset,t)
    q=offset@mat(Rx(79),[0,0,139.7])
    g.objdraw('mic',cam,t,q)
def rendercord(g,t,cam,m,i):
    # Ribbon strip carried by the two projected, independently animated hands.
    p=m['cord_verts'][i];n=len(p)
    vt=np.zeros((n,7),'f4');vt[:,:3]=p
    if 'ribbon' not in g.model:g.model['ribbon']=Mesh(g,'ribbon',dict(verts=p,value=np.zeros(n),part=np.zeros(n),tris=m['cord_tris']))
    mesh=g.model['ribbon'];mesh.buffers[1].write(vt);mesh.hard(cam,t)

def monitorphones():
    """Closed-back ear cups on a sprung double headband, attached in skull space."""
    s=Assembly()
    for d in [-1,1]:
        def a(w,h=0.,z=0.):return (d*w,1.48+h,147.57+z)
        s.rod(a(6.56),a(8.83),4.93,facets=48)
        s.rod(a(8.79),a(9.03),4.72,1,facets=48)
        s.rod(a(9.),a(10.64),4.64,0,0,3.81,facets=48)
        s.rod(a(10.62),a(10.76),3.11,.86,facets=48)
        s.rod(a(10.7),a(10.88),2.88,0,facets=48)
        for j in range(-2,3):
            s.rod(a(10.91,j*.55,-.64),a(10.91,j*.55,.64),.093,1)
        s.rod(a(9.4,0,4.1),a(8.88,0,9.7),.75)
        s.rod(a(9.2,0,6.4),a(9.05,0,7.4),.81,.95)
    for k,r in [(0,1.),(1.62,.56)]:
        s.cable([(9.6*cos(x),1.64-k,155.+7.5*sin(x)) for x in np.linspace(0,pi,14)],r)
    s.cable([(-9.65,1.,143.4),(-11.,.4,132.2),(-11.6,-4.5,121.),(-12.,-12.,104.),(-9.,-20.,62.)],.21)
    return s
def condenser():
    """A hanging side-address capsule, elastic shockmount, grille struts, cable and short boom."""
    s=Assembly()
    s.rod((0,0,-7.9),(0,0,8),2.8,0,facets=40)
    s.rod((0,0,-7.3),(0,0,.25),2.86,.84,facets=40)
    for j in range(12):
        x,y=2.88*cos(j*TAU/12.),2.88*sin(j*TAU/12.)
        s.rod((x,y,.4),(x,y,-7.47),.126)
    for z in np.arange(-7.02,.46,1.11):s.rod((0,0,z),(0,0,z+.13),2.96,0,facets=32)
    for z in [1.1,6.39,7.22]:s.rod((0,0,z),(0,0,z+.235),2.91,1,facets=40)
    for j in range(11):
        a=j*TAU/11;b=(j+1)*TAU/11
        def v(z,r,w):return V(r*cos(w),r*sin(w),z)
        s.rod(v(5.,5.54,a),v(1.,4.,b),.116).rod(v(1.,4.,a),v(5.,5.54,b),.122)
        s.rod(v(5.,5.54,a),v(5.,5.54,b),.256).rod(v(1.,4.,a),v(1.,4.,b),.239)
    s.rod((0,0,7.63),(0,0,12),1.12)
    s.rod((0,0,12),(0,0,13),1.22,1)
    s.rod((0,0,13),(0,0,21),1.03)
    s.rod((0,0,21),(0,0,31),1.63)
    s.rod((0,-3,21),(0,3,21),1.25)
    s.rod((0,-3.13,21),(0,-2.9,21),.69,1)
    s.rod((-1.,0,21),(-79,3.,27),.92)
    s.cable([(0,0,11.2),(-2.,0,18.),(-8.,1,14.),(-24.,1,17.),(-37.,1,24.),(-40.,1,23.),(-57.,1,22.)],.24)
    return s
def note_stand():
    s=Assembly()
    def tab(x,y,z):return V(x,y,z)
    s.box((0,0,0),(29,1,24))
    s.box((0,-1,11.6),(30.4,.75,1.2))
    s.box((0,0,-12.),(31,6.8,1.4))
    s.rod((0,0,-11.),(0,0,-74),1.01)
    s.rod((0,-1.5,-11.7),(0,1.6,-11.7),1.92)
    for i in range(-3,4):
        for j in [-1,0,1]:s.rod((i*3.3,-.6,j*3.3),(i*3.3,.6,j*3.3),.66,.94)
    return s
