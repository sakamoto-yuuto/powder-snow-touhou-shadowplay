"""Column-vector V18 transport in cm. All transforms are time-major."""
from pathlib import Path
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.spatial.transform import Rotation as Rot
from functools import lru_cache
home=Path(__file__).resolve().parent
base=home.parent
T=np.arange(2221)/60+406.
N=len(T)
X,Y,Z=np.eye(3)
I=np.eye(3)
sides=[(1,'.L'),(-1,'.R')]
def tr(a):return np.swapaxes(a,-2,-1)
def mv(m,v):return (m@np.asarray(v)[...,None])[...,0]
def norm(v):return np.linalg.norm(v,axis=-1)
def unit(v):return v/np.maximum(norm(v)[...,None],1e-12)
def dot(a,b):return (a*b).sum(-1)
def matrix(r):
    r=np.asarray(r)
    return Rot.from_rotvec(np.radians(r.reshape(-1,3))).as_matrix().reshape(r.shape[:-1]+(3,3))
def rx(a):return matrix(np.asarray(a)[...,None]*X)
def ry(a):return matrix(np.asarray(a)[...,None]*Y)
def rz(a):return matrix(np.asarray(a)[...,None]*Z)
def xyz(x,y,z):return np.stack(np.broadcast_arrays(x,y,z),axis=-1)
def pose(x=0.,y=0.,z=0.):return rz(z)@ry(y)@rx(x)
def aim(y,x):
    y=unit(y);z=unit(np.cross(x,y))
    return np.stack((np.cross(y,z),y,z),axis=-1)
def rotvec(a):
    return np.degrees(Rot.from_matrix(a.reshape(-1,3,3)).as_rotvec()).reshape(a.shape[:-1])
def mat(q):return Rot.from_quat(q.reshape(-1,4)[:,[1,2,3,0]]).as_matrix().reshape(q.shape[:-1]+(3,3))
def quat(a):
    q=Rot.from_matrix(a.reshape(-1,3,3)).as_quat()[:,[3,0,1,2]].reshape(a.shape[:-2]+(4,))
    q[1:]*=np.cumprod(np.where(dot(q[1:],q[:-1])<0,-1.,1.),axis=0)[...,None]
    return np.ascontiguousarray(q,'f4')
def blend(a,b,t):
    a,b=np.broadcast_arrays(a,b)
    c=rotvec(tr(a)@b)
    return a@matrix(np.reshape(t,(-1,)+(1,)*(c.ndim-1))*c)
def mix(a,b,t):return a+(b-a)*np.asarray(t)[...,None]
def ease(a,b,t=T):
    u=np.clip((t-a)/(b-a),0,1)
    return u*u*(3-2*u)
def at(rows,t=T):
    k=np.array(rows,float)
    return PchipInterpolator(k[:,0],k[:,1:])(np.clip(t,k[0,0],k[-1,0]))
def curve(*values,t=T):return at(np.asarray(values).reshape(-1,2),t)[:,0]
def swing(f,phase=0):return np.sin(2*np.pi*(T-406)*f+phase)
def turns(rows,t=T):return pose(*at(rows,t).T)
@lru_cache(None)
def read(path):
    with np.load(base/path) as a:return dict(a)
def clip(name,indices):
    a=read('performance/clips/'+name+'.npz')
    t=indices.clip(0,len(a['Y'])-1)
    lo=np.floor(t).astype(int);hi=(lo+1).clip(0,len(a['Y'])-1)
    q=a['Y'].astype(float);p=a['Y_loc'].astype(float)
    return mat(mix(q[lo],q[hi],(t-lo)[:,None])),mix(p[lo],p[hi],t-lo)
class Rig:
    def __init__(self,r,n=N):
        self.r=r;self.n=n
        a=self.d=read('summer/'+r+'.rest.npz')
        self.names=list(a['bone_names'])
        self.index={n:i for i,n in enumerate(self.names)}
        self.parent=a['parents']
        m=a['rest'].astype(float)
        self.R=m[:,:3,:3];self.H=m[:,:3,3]
        self.length=norm(a['tails']-self.H)
        self.rel=tr(self.R[self.parent])@self.R
        self.rel[0]=I
        # Remove accumulated single precision scale errors.
        self.rel=Rot.from_matrix(self.rel).as_matrix()
        self.delta=mv(tr(self.R[self.parent]),self.H-self.H[self.parent])
        self.delta[0]=0.
        self.q=np.tile(I,(n,len(self.names),1,1))
        self.loc=np.zeros((n,3))
        self.world=self.q.copy()
        self.pos=np.zeros((n,len(self.names),3))
    def __getitem__(self,n):return self.q[:,self.index[n]]
    def __setitem__(self,n,v):self.q[:,self.index[n]]=v
    def p(self,n):return self.pos[:,self.index[n]]
    def w(self,n):return self.world[:,self.index[n]]
    def tip(self,n):return self.p(n)+self.w(n)[:,:,1]*self.length[self.index[n]]
    def update(self,j):
        if isinstance(j,str):j=self.index[j]
        p=self.parent[j]
        if p<0:self.world[:,j]=self.q[:,j];self.pos[:,j]=self.loc
        else:
            self.world[:,j]=self.world[:,p]@self.rel[j]@self.q[:,j]
            self.pos[:,j]=self.pos[:,p]+mv(self.world[:,p],self.delta[j])
    def solve(self,limit=58):
        for j in range(limit):self.update(j)
    def target(self,n,w):
        j=self.index[n]
        self[n]=tr(self.world[:,self.parent[j]]@self.rel[j])@w
        self.update(j)
    def ik(self,s,goal,pole,hand,weight):
        t='.L' if s>0 else '.R'
        A,B,C=[n+t for n in ('upper_arm','forearm','hand')]
        u=self.p(A)
        x=unit(goal-u)
        pole=unit(pole-x*dot(x,pole)[:,None])
        la,lb=[self.length[self.index[k]] for k in (A,B)]
        d=np.clip(norm(goal-u),abs(la-lb)+1,la+lb-.14)
        da=(d*d+la*la-lb*lb)/(2*d)
        mid=u+da[:,None]*x+np.sqrt(np.maximum(0,la*la-da*da))[:,None]*pole
        # Local X is the flexion hinge. Avoid wrist roll concentrated in the palm.
        v=mid-u;w=u+d[:,None]*x-mid
        hinge=unit(np.cross(w,v))
        upper=aim(v,hinge)
        fore=aim(w,hinge)
        baseline=fore@self.rel[self.index[C]]
        offset=tr(fore)@hand@self.rel[self.index[C]].T
        handtwist=np.degrees(np.arctan2(offset[:,0,2]-offset[:,2,0],offset[:,0,0]+offset[:,2,2]))
        # Unwrap only on a connected contact interval.
        active=weight>.03
        if active.any():
            ix=np.where(active)[0];unwrap=np.unwrap(handtwist[ix],period=360.)
            handtwist[ix]=unwrap-360*np.rint(np.median(unwrap)/360.)
        fore=fore@ry(np.clip(handtwist*.92,-146,146))
        for n,W in ((A,upper),(B,fore),(C,hand)):
            self.target(n,blend(self.w(n),W,weight))
        return d
    def skin(self,p,n):
        j=self.index[n]
        return mv(self.w(n)@self.R[j].T,p-self.H[j])+self.p(n)
if __name__=='__main__':
    b=Rig('B')
    b.q,b.loc=clip('medal_memory',np.arange(N).astype(float))
    b['root']=rz(90)
    b.loc=mv(rz(90),b.loc)*.661
    b.solve()
    for i in [0,20,32,46,52,56,60,61,62,63,64,68,72]:
        print(i,'loc',b.loc[i].round(1),'head',b.p('head')[i].round(1),'R hand',b.p('hand.R')[i].round(1),'palm',b.tip('hand.R')[i].round(1),'L palm',b.tip('hand.L')[i].round(1))
