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

if __name__=='__main__':
    from scipy.optimize import least_squares
    import os
    print('PID',os.getpid())
    seed=np.array((20.,48.,-29.,162.,11.,-5.,-8.))
    def residual(x):
        elbow,wrist,grip,head,tip,upper,fore,hand=sample(x)
        n=-hand[:,1]
        return np.r_[(x-seed)/np.array([8,12,12,9,10,8,8]),
                    (head-[2.25,-16.3,137.94])/.18,
                    (n-[-.24,.77,.594])/.12,
                    (elbow-[19.,-15.,112.])/[2.5,3.,2.],
                    (wrist-[10.,-19.,126.])/3.]
    result=least_squares(residual,seed,bounds=([10,32,-49,132,-22,-12,-15],[35,59,-10,184,40,9,12]))
    print('sol',result.x)
    base=np.array((18.,8.,23.,18.,18.,0.,0.))
    for t in np.arange(0,1.001,.125):
        q=base*(1-t)+result.x*t
        a,b,c,d,e,U,F,H=sample(q)
        print(round(t,3),'elbow',a.round(1),'wrist',b.round(1),'grip',c.round(1),'top',d.round(1),'end',e.round(1),'bend',round(acos(np.dot(U[:,0],F[:,0]))/pi*180,2),'axis',(-H[:,1]).round(2))
