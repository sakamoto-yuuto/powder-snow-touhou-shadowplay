"""Keep the inscription and paper fixed while easing the receiver's bend."""
from stride import *
from grip import Grip,diskdist,fingers
from clearance import log
from scipy.optimize import least_squares
import os
log(f"PID {os.getpid()} {sys.executable} {' '.join(sys.argv)}，仅本机 CPU，勿停。")
fit=Grip('B')
f=read("medallion/grips.npz")
q=rotvec(f['BL'])
seed=np.r_[q[0],q[1,0],q[2,0],q[3::3,0],q[4::3,0]]
fit.basis=f['Br']
fit.choose(np.arange(len(fit.P)))
start=np.r_[f['Bp'],0.,0.,0.,seed]
base,h,W=fit.points(start)
d=diskdist(base)
ids=[np.where(fit.G==j)[0][d[fit.G==j].argmin()] for j in range(5)]
print('old',f['Bp'],W,d[ids].round(3),base[ids].round(2))
fit.choose(np.unique(np.r_[np.arange(0,len(fit.P),43),np.argsort(d)[:270],ids]))
target=base[ids].copy()
home=start.copy()
home[:3]=[-10.51,-7.52,-8.0]
x=start.copy()
for k in range(4):
    def penalty(x):
        p,h,W=fit.points(x)
        d=diskdist(p)
        per=np.array([d[fit.G==j].min() for j in range(5)])
        return np.r_[(x[:3]-home[:3])*np.array([1.2,1.52,1.1]),(x[3:6]-home[3:6])*.014,(W[:,1]-np.array([.31,.785,.54]))*10.8,(x[6:]-home[6:])*.017,
             np.minimum(0,d-.009)*5.6,per*[15,14,9,2,.8],
             np.minimum(0,-p[:,0]-2.4)*.9,np.minimum(0,-p[:,2]-1.1)*1.6,
             [norm(p[fit.G==j]-target[j]).min()*1.25 for j in range(3)],
             np.maximum(0,h[32,1]+.36)*1.76,
             np.maximum(0,h[29,1]+.49)*1.98]
    res=least_squares(penalty,x,max_nfev=42,ftol=1.e-5,xtol=1e-5,bounds=(
       np.r_[[-18]*3,[-100]*3,[-46,-36,-45,-24,-15],[-16]*4,[-9]*4],
       np.r_[[18]*3,[100]*3,[55,41,39,60,47],[58]*4,[70]*4]))
    x=res.x
    fit.choose(np.arange(len(fit.P)))
    p,h,W=fit.points(x)
    d=diskdist(p)
    ids=[np.where(fit.G==j)[0][d[fit.G==j].argmin()] for j in range(5)]
    print(k,res.cost.round(3),x[:6].round(2),d[ids].round(3),p[ids].round(2))
    fit.choose(np.unique(np.r_[np.arange(0,len(fit.P),43),np.argsort(d)[:270],ids]))
print('wrist',x[:3],W,'ctrl',x[6:])
np.savez(here/'receive.npz',Bp=x[:3],Br=W,BL=fingers(x[6:]),BR=fingers(x[6:],-1))
log(f"PID {os.getpid()} 完成 {here/'receive.npz'}，指面最近点 cm {d[ids].round(3)}，下一步看肩肘。")
