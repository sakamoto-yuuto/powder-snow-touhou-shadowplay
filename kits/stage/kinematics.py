"""Orthogonal frames and deterministic angle curve for a rigidly held microphone."""
from math import sin,cos,radians,acos,pi
import numpy as np

A=np.array([12.37,.05,124.18])
E=np.array([19.06,1.39,103.05])
W=np.array([26.16,-1.51,84.47])
L=np.linalg.norm(E-A)
M=np.linalg.norm(W-E)
mic_axis=7.87
def basis(a,b,r):
    a,b,r=map(radians,(a,b,r))
    S=np.array((sin(a),-cos(a)*sin(b),-cos(a)*cos(b)))
    N=np.array((0.,-cos(b),sin(b)))
    X=np.cross(N,S)
    axis=cos(r)*N-sin(r)*X
    return np.stack((S,-axis,np.cross(axis,S)),axis=-1)

def sample(x):
    ua,ub,fa,fb,roll,wa,wb=x
    upper=basis(ua,ub,0.)
    fore=basis(fa,fb,roll)
    hand=basis(fa+wa,fb+wb,roll)
    elbow=A+L*upper[:,0]
    wrist=elbow+M*fore[:,0]
    grip=wrist+7.64*hand[:,0]-2.748*hand[:,2]
    head=grip-mic_axis*hand[:,1]
    tip=grip+10.4*hand[:,1]
    return elbow,wrist,grip,head,tip,upper,fore,hand
