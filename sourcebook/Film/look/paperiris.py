"""Pivot the camera round the moving paper, not through the next blank leaf."""
from projector import *
def corner(t):
    P=notebook()['paper'][fnum(t)].astype(float)
    u=clamp((t-71.33)/.785)
    roll=step(71.224,71.638,t)
    whip=step(71.424,71.634,t)
    track=step(71.384,71.62,t)
    # Hold a small amount of the wrist recoil. Let the viewer feel the page's weight.
    lag=gate(t,71.156,71.352,71.368,71.554)
    X=notebook()['paper'][fnum(t-.134)].astype(float)
    M=rots(qmix(quat(P[:3,:3]),quat(X[:3,:3]),.66*lag))
    y=unit(V(.215+.076*roll,-1.,.028-.115*whip))
    roll0=Rz(-1.71+5.27*roll)
    x=unit(np.cross(V(0,0,1),y))
    axis=np.stack([x,unit(np.cross(y,x)),y],1)@roll0
    curl=np.sin(pi*u)*.94*(.62+np.cos(pi*u)*.58)
    angle=2*pi*u*u*(3.-2*u)-.36*curl
    L=11.65+4.64*whip-1.88*step(71.54,71.635,t)
    half=.5*curl*L/20.61
    ll=L*np.sinc(half/np.pi)
    p=V(.515*sin(pi*u)*sin(L/20.61*2.21),-.226*cos(angle*.5)-ll*sin(angle+half),10.02+.244*sin(angle*.5)-ll*cos(angle+half))
    # A paper-local camera, avoiding the back side of the turning ink.
    aim=at(P,mix((0.,0.,0.),p,track))+.58*lag*(X[:3,3]-P[:3,3])
    face=M@Rx(-math.degrees(angle+half*1.87)*step(71.489,71.62,t))@axis
    w=46.23-6.1*roll-32.47*whip**1.20-1.26*step(71.515,71.603,t)
    return framecam(face,aim,w,(.523-.042*track+.123*step(71.50,71.617,t),.512-.009*roll),0.,2175.,2400.)

def flight(d,base):
    # A few frames of overlap across the edit. The raised sheet flies out above
    # the optical axis, exposing the next pen insert under the moving lower edge.
    from quarto_lens import peel
    if not hasattr(d.g,'get'):return base
    dt=(d.f-4296)/60.
    if dt<0. or dt>.215:return base
    p=notebook()['paper'][4296].astype(float)
    m=corner(71.6)@p
    shift=-1.79*dt-60.2*dt*dt
    m[1,:]+=(-shift)*m[3,:]
    m[0,:]-=.61*(-shift)*m[3,:]
    # Keep projecting the authentic moving surface. The camera is no longer attached.
    t=71.6+dt*.18
    with extra(d.g):
        mask=d.raw(lambda g:peel(g,m,t))
    return d.ink(base,mask,e=1.35,d=.29,line=.06,rim=.165)
