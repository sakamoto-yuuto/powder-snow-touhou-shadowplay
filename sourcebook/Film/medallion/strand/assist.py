"""Retract free supporting left hand after relinquishing the disk."""
from hand import *
idx=np.r_[7:10,27:42]
def new():
    # Let flexor movement trail the wrist, then open the hand into the counter swing.
    w=curve(441.354,0.,441.434,.57,441.54,1.,441.67,.88,441.81,.77,441.911,.59,442.134,0.)
    world=b.w('upper_arm.L').copy()
    b.target('upper_arm.L',ry(-12.8*w)@world)
    b.solve()
    for k in range(4):
        for j,phi in enumerate([4.,6.,2.8]):
            lag=.011*k+.008*j
            a=ease(441.358+lag,441.621+lag)*(1.-ease(441.79+lag,442.049+lag))
            b.q[:,30+3*k+j]=b.q[:,30+3*k+j]@rx(phi*a*(1.-.11*k))
    b.solve()
    q=z['b'].copy()
    upd=quat(b.q)
    upd=np.where((dot(upd,q)<0)[...,None],-upd,upd)
    k=np.flatnonzero((T>441.354)&(T<442.134))
    q[np.ix_(k,idx)]=upd[np.ix_(k,idx)]
    return q
if __name__=='__main__':
    q=new()
    np.savez(here/'assist.npz',b=q[:,idx],ids=idx)
    for i in range(2121,2171,4):
        print(i,'shoulder',b.p('upper_arm.L')[i].round(2),'left',b.p('hand.L')[i].round(2),'right',b.p('hand.R')[i].round(2))
