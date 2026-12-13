"""Fit barrel and edge to the deformed, original V18 finger pads."""
import sys
sys.dont_write_bytecode=True
from geom import *
from scipy.optimize import least_squares
D=dict(np.load(HERE.parent/'costume/W.npz'))
def report(f,init,p,digit):
    a=f(init,p,digit)
    print('start',init,np.asarray(a).round(3),flush=True)
    res=least_squares(f,init,args=(p[::7],digit[::7]),max_nfev=60,diff_step=3e-5)
    q=res.x
    print('sample',q,f(q,p,digit).round(3))
    res=least_squares(f,q,args=(p[::2],digit[::2]),max_nfev=30,diff_step=1e-4)
    print('res',res.x,f(res.x,p,digit).round(3),flush=True)
def barrel(v,p,digit):
    x,y,a,b=v
    axis=unit(np.array([a,b,1.]))
    base=np.array([x,y,0.])
    r=p-base
    h=mul(axis[None,:],r)[...,0]
    gap=norm(r-h[:,None]*axis)-.39
    g=np.array([np.min(gap[digit==i]) for i in range(-1,5)])
    return np.r_[g[1:4],np.minimum(0,g[[0,4,5]]),.05*(v-[3.93,9,.66,.22])]
def page(v,p,digit):
    x,a,b=v
    n=unit(np.array([-1.,a,b]))
    r=p-np.array([x,8.,0.])
    h=mul(n[None,:],r)[...,0]
    gap=h*np.where(digit==0,1,-1)-.13
    along=r[:,1]-h*n[1]
    g=np.array([np.min(np.maximum(gap[digit==i],-along[digit==i])) for i in range(-1,5)])
    return np.r_[g[1:3],np.minimum(0,g[[0,3,4,5]]),.03*(v-[-2.55,-.15,.55])]
report(barrel,np.array([3.93,9.,.66,.22]),*hand('R',GRIPS['write'],D))
report(page,np.array([-2.55,-.11,.55]),*hand('L',GRIPS['pinch'],D))
