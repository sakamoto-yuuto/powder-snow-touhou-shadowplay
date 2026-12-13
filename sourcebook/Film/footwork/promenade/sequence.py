"""Contacts, stage marks and phrasing. Each row is a choice of feet and landing time."""
from archive import *
import core,cast,gpu
sys.path.insert(0,str(FOOT))
import proof,narrow
import staging as st
import dance
from rhythm import rolly,walkcurve
from staging import rz,ry,rx,tr,mv,unit,norm,dot,rig,shoes,Rot,T,FPS,N,SimpleNamespace,smoothstep
from scipy.ndimage import gaussian_filter1d as gf
from scipy.interpolate import PchipInterpolator,CubicSpline
from functools import lru_cache
assert Path(cast.__file__).parent==(FILM/'look' if Path(sys.argv[0]).name=='mainline.py' else FILM/'qa'/'motion-base')
names=['foot.L','foot.R']
def ramp(t,a,b):return smoothstep((t-a)/(b-a))
def hold(t,a,b,c,d):return ramp(t,a,b)*(1-ramp(t,c,d))
def bell(t,a,b,c):return ramp(t,a,b)*(1-ramp(t,b,c))
def timed(t,knots,values,sigma=2.35):
    val=PchipInterpolator(knots,values,axis=0)(np.clip(t,knots[0],knots[-1]))
    return gf(val,sigma,axis=0) if sigma>0 else val
def R(x):return rz(x)[:2,:2]
def event(title,mode,dest,lead,times,fractions,curve=(0,0,0),radius=0,custom=None):
    assert len(times)==len(fractions)
    return SimpleNamespace(title=title,mode=mode,dest=np.array(dest,float),lead=lead,times=times,fractions=fractions,curve=np.array(curve,float),radius=radius,custom=custom)
def script(tag):
    if tag=='R':
        a=[
        event('arrival','walk',(108,30,-10),'R',[(192.894,193.49),(193.535,194.12),(194.158,194.73),(194.765,195.33),(195.379,195.96),(196.12,196.61)],[.163,.375,.596,.809,1.,1.],(-12.,7.,-24.)),
        event('from wing','walk',(94,-5,-16),'R',[(246.82,247.375),(247.54,248.075)],[1.,1.],(0.,0.,-3.)),
        event('cross','walk',(72,-56,-9),'L',[(251.23,251.70),(251.805,252.32),(252.48,252.906)],[.429,1.,1.],(.2,.1,-6.)),
        event('approach','walk',(36,-83,-19),'R',[(297.65,298.17),(298.32,298.81),(298.98,299.43)],[.628,1.,1.],(.18,-.6,-24.),custom={0:(np.array([39.65,-68.5]),-40.)}),
        event('turn away','pivot',(31,-82,89),'L',[(325.90,326.40),(326.62,327.12),(327.32,327.745)],[.52,1.,1.],(10.0,-2.,2.)),
        event('pass','walk',(65,-85,73),'L',[(336.21,336.75),(336.94,337.44)],[1.,1.],(0.,0.,3.)),
        event('face','pivot',(68,-90,8),'R',[(339.63,340.13),(340.39,340.89)],[1.,1.],(.8,-2.,-4.)),
        event('rally','side',(46,-114,-5),'R',[(363.10,363.69),(363.91,364.44)],[1.,1.],(0,0,-9.)),
        ]
    else:
        a=[
        event('cross','walk',(-65,-55,12),'L',[(251.36,251.84),(251.935,252.46),(252.517,253.08),(253.24,253.70)],[.263,.658,1.,1.],(.8,-2.,19.)),
        event('answer','walk',(-51,-88,19),'L',[(293.16,293.70),(293.90,294.38)],[1.,1.],(.3,0.,3.)),
        event('approach','side',(-36,-87,17),'L',[(297.81,298.28),(298.74,299.18)],[1.,1.],(.3,0.,1.)),
        event('turn away','pivot',(-31,-82,-90),'R',[(325.50,326.03),(326.25,326.78),(327.02,327.46)],[.52,1.,1.],(-10.,-1.,-2.)),
        event('pass','walk',(-61,-87,-70),'R',[(334.96,335.50),(335.72,336.22)],[1.,1.],(-.3,0.,-3.)),
        event('face','pivot',(-64,-93,-6),'L',[(339.09,339.57),(339.86,340.37)],[1.,1.],(-.8,-2.,4.)),
        event('rally','side',(-46,-114,5),'L',[(361.92,362.49),(362.73,363.26)],[1.,1.],(0,0,9.)),
        ]
    side=-1 if tag=='Y' else 1
    add=0 if tag=='Y' else .46
    a.append(event('turn','spin',(55*side,-110,355*side),'L' if tag=='Y' else 'R',
        [(x+add,y+add) for x,y in [(378.93,379.38),(379.49,379.87),(379.95,380.32),(380.405,380.735),
         (380.81,381.165),(381.25,381.63),(381.77,382.21)]],
        [.147,.306,.481,.653,.835,1.,1.],radius=15.0))
    return a
def path(event,u):
    u=np.array(u,float)
    pos=event.before+(event.dest-event.before)*u[...,None]+np.sin(u[...,None]*np.pi)*event.curve
    if event.mode=='spin':
        a=2.*np.pi*u
        s=np.sign(event.dest[0])
        pos[...,0]+=s*event.radius*(1.-np.cos(a))
        pos[...,1]-=event.radius*np.sin(a)
    return pos
def contacts(tag,events):
    g=rig(tag)
    init=np.asarray(st.START[tag],float);a=init[:2]
    flat=np.array([g.h[k][2] for k in names]);ys=np.array([g.h[k][1] for k in names])
    origin=np.array([a+R(init[2])@g.h[k][:2] for k in names])
    current=origin.copy();az=np.array([init[2]]*2)
    widths=7.15 if tag=='Y' else 7.55;stagger=1.80 if tag=='Y' else -1.65
    for ev in events:
        ev.before=init
        ev.points=[]
        ev.start=max(ev.times[0][0]-.394,192.65 if tag=='R' else 251.05)
        ev.finish=ev.times[-1][1]+.477
        ev.rest=origin.copy()
        ev.xyz0=current.copy()
        ev.prev_angles=az.copy()
        for i,((launch,land),u) in enumerate(zip(ev.times,ev.fractions)):
            j=(i+int(ev.lead=='R'))%2;s=1-2*j
            at=path(ev,u)
            align=i>=len(ev.fractions)-2
            width=widths if align else {'pivot':8.0,'walk':4.82,'side':7.0,'spin':7.8}[ev.mode]
            stagger_i=stagger if align else (.3 if ev.mode=='spin' else 0.)
            if ev.title=='from wing':stagger_i=4.42
            end=at[:2]+R(at[2])@np.array([s*width,ys[j]+s*stagger_i])
            yaw=float(at[2]+s*(5. if align else 3.))
            if ev.custom and i in ev.custom:end,yaw=ev.custom[i]
            size=float(norm(end-current[j]))
            swing=SimpleNamespace(j=j,i=i,s=s,launch=launch,land=land,u=u,P=current[j].copy(),A=az[j],Q=end.copy(),
                B=yaw,length=size,close=i==len(ev.fractions)-1,flat=flat[j],before=ev.before.copy())
            current[j]=end;az[j]=yaw
            swing.station=current[1-j].copy()
            ev.points.append(swing)
        init=ev.dest
    return events
def sequence(tag):
    return contacts(tag,script(tag))
def report():
    for tag in 'YR':
        for ev in sequence(tag):
            print(tag,ev.title,ev.mode,ev.start,ev.finish)
            for f in ev.points:
                print('LR'[f.j],f.launch,f.land,f.P.round(1),f.Q.round(1),round(f.length,1),round(f.A,1),round(f.B,1),'gap',round(float(norm(f.station-f.Q)),1))
if __name__=='__main__':report()
