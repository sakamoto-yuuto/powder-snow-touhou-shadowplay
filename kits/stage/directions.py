"""Local 60 Hz camera study. World coordinates in centimetres."""
from math import sin,cos,radians
import numpy as np
from dataclasses import dataclass
FPS=60
START=0.
FRAMES=6120
END=START+FRAMES/FPS
A=16/9
BLOCK={'Y':(36.2,.0,1.,10.2),'R':(-36.2,2.,1.025,-9.7)}
@dataclass
class Take:
    s:float
    label:str
    subject:str
    h:tuple
    z:tuple
    a:tuple
    e:tuple
    lens:tuple
    dx:tuple=(0.,0.)
    dy:tuple=(0.,0.)
    roll:tuple=(0.,0.)
    base:float=.41
    track:float=1.
    focus:str=''
    hold:bool=False
    @property
    def i(self):return int(round((self.s-START)*FPS))
    def sample(self,k):
        return max(0.,min(1.,(k-self.i)/max(1.,self.last-self.i-1)))
CUTS=[
 Take(START,'cut-01','B',(119.,89.),(121.,132.),(35.,13.),(-7.,.76),(67.,78.),(1.,0.),base=.90),
 Take(1.585,'cut-02','B',(89.,73.),(132.,136.3),(13.,-10.),(.76,3.4),(78.,85.),base=.46),
 Take(6.865,'cut-03','Y',(46.,37.4),(143.5,146.96),(-21.,-4.),(5.3,2.1),(92.,99.),(-.98,.39),roll=(2.3,.0)),
 Take(9.416,'cut-04','R',(44.6,37.8),(145.,147.),(18.,27.),(1.1,-1.44),(94.,104.),(-2.47,-2.7)),
 Take(12.683,'cut-05','Y',(84.,71.),(128.5,131.3),(-65.,-54.),(5.2,2.81),(62.,69.),(10.,11.3),(-8.,-4.),(-2.4,-1.)),
 Take(15.437,'cut-06','Y',(26.2,18.2),(108.,105.),(14.,37.),(26.,33.),(74.,95.),(.87,1.26),(.23,.04),(-4.,2.75),base=.25),
 Take(18.243,'cut-07','B',(228.,198.),(84.,84.),(-41.,-22.),(11.,4.7),(49.,54.),(-7.,-3.),(2.,0.),base=.18),
 Take(20.697,'cut-08','B',(78.,67.),(135.5,138.8),(-11.,2.6),(2.9,.58),(101.,108.)),
 Take(22.625,'cut-09','Y',(39.6,32.2),(146.56,148.56),(-28.,-3.5),(.84,-1.96),(99.,106.),(2.6,1.4)),
 Take(25.67,'cut-10','R',(44.5,36.8),(143.4,147.1),(-49.,-64.),(-1.3,-4.1),(85.,92.),(3.49,7.22),(-1.,-.61)),
 Take(28.8,'cut-11','B',(120.,90.),(119.7,133.1),(162.,189.),(-6.1,-3.53),(57.,53.),(.0,2.7),(0.,2.3),(-1.,.0),base=.51),
 Take(31.412,'cut-12','B',(122.,208.),(115.,83.7),(34.,8.),(-1.1,-3.35),(55.,43.5),(-.3,-4.),(0.,-.5)),
 Take(34.795,'cut-13','R',(51.,40.),(141.3,146.5),(-3.,21.),(3.,2.),(83.,91.),(-2.75,-2.17),(-2.,-1.8)),
 Take(38.519,'cut-14','Y',(33.8,44.),(147.93,144.1),(41.,18.),(-2.1,-1.55),(101.,103.),(-2.76,-3.66),(-1.73,-.5)),
 Take(42.738,'cut-15','B',(72.,80.2),(137.,132.6),(-16.,-27.),(1.,3.),(91.,87.),(-.7,-1.)),
 Take(44.88,'cut-16','R',(56.3,44.6),(139.8,144.6),(-5.,16.3),(-4.3,-.7),(86.,93.),(1.36,-1.22),(-2.,-1.),(-1.5,.55),base=.31),
 Take(48.72,'cut-17','R',(33.7,29.45),(149.18,151.),(-26.,-38.),(4.,5.),(101.,94.),(2.23,2.77),(-1.1,-1.)),
 Take(50.807,'cut-18','Y',(40.6,42.25),(146.4,143.6),(-6.4,-21.),(2.3,3.61),(87.,98.),(-1.28,-1.53)),
 Take(55.335,'cut-19','R',(35.5,38.5),(148.4,147.55),(24.6,33.),(3.3,4.7),(95.,110.),(-1.6,-1.6),(.0,.6),base=.82),
 Take(56.982,'cut-20','Y',(78.,38.),(126.9,146.8),(33.,-8.7),(-3.1,.96),(77.,96.),(-23.4,2.52),(-7.,-.4),(.65,-.57),base=.32),
 Take(62.495,'cut-21','R',(48.9,38.7),(141.24,145.7),(16.,29.),(-5.6,-1.6),(94.,108.),(-2.43,-2.37),(-2.9,.0),(1.4,.1),base=.31),
 Take(65.154,'cut-22','R',(24.,20.9),(108.,109.),(-31.,-8.),(25.6,19.7),(89.,91.),(-1.7,-.98),(.13,.08),(2.66,-2.1),base=.54),
 Take(67.057,'cut-23','B',(113.,66.9),(114.8,139.),(-31.,.7),(-3.7,.3),(63.,112.),(2.1,0.),(0.,-.55),base=.43),
 Take(72.697,'cut-24','R',(39.8,46.1),(147.67,144.),(-55.,-38.),(-1.,2.3),(93.,87.),(3.4,3.2),(-1.4,-1.43)),
 Take(76.55,'cut-25','Y',(42.2,31.9),(144.3,149.),(44.,66.),(2.2,1.7),(101.,114.),(-3.62,-3.73),(-.54,-.3)),
 Take(79.586,'cut-26','B',(233.,121.),(88.9,117.82),(-135.7,-178.25),(13.1,4.86),(55.,61.),(4.,0.),(0.,1.),(1.6,-.6),base=.38),
 Take(84.047,'cut-27','R',(50.,35.),(144.,148.7),(5.,-37.),(-3.4,2.),(85.,91.),(-1.66,2.56),(.0,-.8)),
 Take(87.479,'cut-28','Y',(36.4,46.2),(147.5,143.6),(-31.,-5.),(-1.,-4.),(101.,110.),(.51,.65),(-.4,-.1)),
 Take(90.923,'cut-29','B',(71.,84.5),(137.1,130.7),(9.,5.35),(1.55,.5),(97.,88.),base=.51),
 Take(94.85,'cut-30','B',(132.,242.),(112.,83.),(-14.,-.46),(1.8,6.),(61.,48.),(-1.,.0),(.0,.0),base=.79)
]
for j,c in enumerate(CUTS):c.last=CUTS[j+1].i if j+1<len(CUTS)else FRAMES
assert CUTS[0].i==0 and all(a.i<a.last for a in CUTS)
def section(i):
    return next(c for c in reversed(CUTS)if c.i<=i)
def ease(x):
    if x<=0:return .0
    if x>=1:return 1.
    return x*x*(3.-2.*x)
def delta(u,v,h):return u+(v-u)*h
def camera_at(k,heads=None,hands=None):
    c=section(k)
    a=c.sample(k)
    q=(1.-c.base)*a+c.base*ease(a)
    def val(v):return delta(v[0],v[-1],q)
    sign=1. if c.label in ('cut-06','cut-22')else -1.
    el=val(c.e);az=sign*val(c.a)
    if c.label=='cut-26':
        az=sign*delta(*c.a,1.-(1.-q)**1.93)
    ca,sa=cos(radians(az)),sin(radians(az))
    ce,se=cos(radians(el)),sin(radians(el))
    normal=np.asarray([sa*ce,-ca*ce,se],np.float64)
    horiz=np.asarray([ca,sa,0.],np.float64)
    vertical=np.cross(normal,horiz)
    b=radians(sign*val(c.roll))
    right=horiz*cos(b)+vertical*sin(b)
    up=vertical*cos(b)-horiz*sin(b)
    y=(val(c.dy))
    if c.subject=='B':
        aim=np.array([0.,.99+y,val(c.z)])
        s=1.
        if heads:
            average=(heads['Y']+heads['R'])*.5
            change=average-np.array([0.,-2.863,151.65])
            aim+=change*np.array([.406,.457,.373])*ease((aim[2]-84)/52)
    else:
        role=c.subject;x0,y0,s,r=BLOCK[role]
        middle=np.array([x0+3.8*s*sin(radians(r)),y0-3.8*s*cos(radians(r)),149.8*s])
        anchor=middle.copy()
        z=val(c.z)
        anchor[2]=z*s
        if heads:anchor+=(heads[role]-middle)*c.track*(.47+.53*ease((z-122)/21))
        aim=anchor+np.array([0.,s*y,0.])
    if c.label in ('cut-06','cut-22'):
        # Track the free arm. A little drift ahead of the palm gives the falling crystal room.
        hand=hands[c.subject] if hands else np.asarray(((-70.,-32.,108.) if c.subject=='Y'else (73.,-33.,108.)))
        aim=hand+right*val(c.dx)+up*(1.36 if c.subject=='Y'else 1.84)+normal*val(c.dy)
    h=val(c.h)*s
    if c.label not in ('cut-06','cut-22'):aim+=right*s*val(c.dx)*sign
    if c.label=='cut-23':
        breath=ease((k-4090)/161)*(1.-ease((k-4300)/61))
        h+=5.14*breath
        aim[2]-=4.2*breath
    lens=val(c.lens)
    radius=h*lens*A/36.
    eye=aim+radius*normal
    # Orthogonal camera basis. The same matrix is stored as a Blender camera quaternion.
    return dict(cut=CUTS.index(c),label=c.label,subject=c.subject,az=az,el=el,height=h,lens=lens,distance=radius,
                eye=eye,aim=aim,right=right,up=up,normal=normal,progress=a)
def projection(cam,aspect=A,near=1.,far=5000.):
    view=np.eye(4,dtype='f8')
    view[:3,:3]=np.vstack([cam['right'],cam['up'],cam['normal']])
    view[:3,3]=-view[:3,:3]@cam['eye']
    mm=2.*cam['distance']/cam['height']
    proj=np.array([[mm/aspect,0,0,0],[0,mm,0,0],[0,0,(far+near)/(near-far),2*far*near/(near-far)],[0,0,-1.,0]],'f8')
    return np.asarray(proj@view,'f4')
def printlist():
    for i,c in enumerate(CUTS,1):print('%02d %4d..%4d   %s  %6.2f   %s'%(i,c.i,c.last-1,c.subject,c.s,c.label))
if __name__=='__main__':printlist()
