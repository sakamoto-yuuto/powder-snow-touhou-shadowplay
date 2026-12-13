"""Grounded Touya shots. Imported lazily by reelone, duets and reelthree."""
from theatre import *
from functools import lru_cache
import json

FOOTSTEPS=ROOT/'walk'/'stride'/'footprints.json'
@lru_cache(None)
def printmap():
    return json.loads(FOOTSTEPS.read_text(encoding='utf8'))

def impressions(d,back,cam,clip,amount,road=False):
    # Recover world x/y from the ground homography. Both the toe and its shadow
    # use precisely this same camera, including perspective, roll and lens shift.
    H=np.linalg.inv(cam[np.ix_([0,1,3],[0,1,3])])
    frames={'intro':383,'snow':10702,'lane':9586}
    f=d.f-frames[clip]
    trails=[]
    for mark in printmap()[clip]:
        start=mark['strike_frame']
        if start>f:continue
        sec=(f-start)/60.
        weight=1.-step(1.08 if road else 1.64,1.68 if road else 2.68,sec)
        if weight<.001:continue
        # The first print predates the cut. All following prints load from heel to ball.
        fill=1. if mark['starts_grounded'] else step(-1,max(4,min(10,mark['flat_frame']-start)),f-start)
        trails.append((*mark['sole_center_cm'][:2],*mark['forward_xy'],weight,fill,1. if mark['side']=='L' else -1.,0.))
    # mat4 columns are used in pairs. A print stores centre and heading then load / foot.
    strokes=np.zeros((8,4),'f4')
    for i,mark in enumerate(trails[-4:]):
        strokes[2*i:2*i+2]=np.asarray(mark).reshape(2,4)
    return d.scene('stride_marks',dict(backdrop=back),ground=H,trail0=strokes[:4].T,trail1=strokes[4:].T,
                   intensity=amount,keyboard=int(road))
def profile(d):
    t,u,v,a,n=d.t,d.u,d.v,d.a,d.n
    if n=='street':
        p=walking(t,'intro')
        s=-.83+1.31*u
        b=d.art('records',pan=s,zoom=1.+.12*u,prog=.02+.87*u,feed=tvstage(d),glass=.45*a)
        c=camera((-3.,p.l[1],0.),171.-5*v,-8.-3*a,475+41*u,(.376-.022*s,.87+.016*u),646-37*v,.25*sin(t*1.5))
        b=impressions(d,b,c,'intro',.41)
        with extra(d.g):echo=d.actor(p,c@casting(-1.22,-3.1),trim=0.)
        b=d.ink(b,echo,e=0.,d=0.,o=.8,mode=2)
        b=d.ink(b,d.actor(p,c,.4),e=1.68,d=.31)
        return d.fx(b,.74,wind=.35,light=(.59+.24*u,.238+.05*v,.39*a,.6))
    if n=='sneaker':
        p=walking(t,'intro')
        c=camera((-4.,p.l[1]-6.,12.),117.+19*v,-2.-11.*u,102.+18.*v,(.49,.54),141.,-5.+7*u)
        bg=impressions(d,d.sky(0),c,'intro',.34)
        with extra(d.g):echo=d.actor(p,c@casting(.81,-1.84),trim=.1)
        bg=d.ink(bg,echo,e=0,d=0,o=.53,mode=2)
        b=d.ink(bg,d.actor(p,c,1.),e=1.32,d=.82)
        # Heel hit measured from the rubber contact, prior to the flat print.
        dt=t-(383+315)/60.
        pt=project(c,V(2.92,-493.13,0.))
        return d.fx(b,.47,8,(*pt,clamp(dt),gate(dt,-.008,.018,.29,.66)))
    if n=='stop':
        f=walking(t,'lane')
        # The lamp-post bases and footprints share the pram lane's exact pan and zoom.
        progress=clamp(-f.l[1]/241.)
        pan=-.28-1.11*progress
        lens=1.+.064*v
        b=d.art('avenue',pan=pan,zoom=lens,trim=(1,-.387,1,.84))
        centre=(.5+(.104-76.*pan/1920.)*lens,.5+.348*lens)
        c=camera((0.,-120.,0.),92.,-5.,589./lens,centre,762.)
        b=impressions(d,b,c,'lane',.39)
        with extra(d.g):sh=d.actor(f,c@casting(1.27,2.2))
        b=d.ink(b,sh,e=0,d=0,mode=2,o=.64)
        b=d.ink(b,d.actor(f,c,.71),e=2.41,d=.31)
        return d.fx(b,.87,light=(.463+.237*v,.196+.063*v,.56*a,.47))
    if n=='keysroad':
        p=walking(t,'snow')
        c=camera((0,p.l[1],26),156.+33*u,-50.-24*v,395.-32.*v,(.653,.647-.078*v),616.,-10+14*u)
        b=impressions(d,d.sky(0),c,'snow',.60,True)
        with extra(d.g):s=d.actor(p,c@casting(-.13,-.84))
        b=d.ink(b,s,e=0,d=0,o=.62,mode=2)
        b=d.ink(b,d.actor(p,c,.75),e=2.,d=.34)
        return d.fx(b,.39)
    if n=='shadowt':
        f=walking(t,'shadowt').place(-3.,0.,0.)
        c=camera((0.,-11.-4.*v,84),-78.-10*v,-1.,414.-24*v,(.702+.012*u,.518),633.)
        b=d.sky(3,at=(.777,.45),args=(.341-.073*u,.19,.61,.09),flip=0.)
        with extra(d.g):sh=d.actor(f,c@casting(-1.05,-1.4))
        b=d.ink(b,sh,0.,e=0.,d=0,o=.5,mode=2)
        return d.fx(d.ink(b,d.actor(f,c,.68),e=2.,d=.44),.49)
    raise ValueError(n)
