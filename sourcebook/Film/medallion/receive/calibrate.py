"""Fit boy-hand pads to opposite paper faces using his actual skinned mesh."""
from probe import *
from grip import Grip,fingers
from scipy.optimize import least_squares
old=read('medallion/grips.npz')
turn=ry(90)@rx(180)
fixed=turn@old['Gr']
def initial():
    q=rotvec(old['GL'])
    seed=np.r_[q[0],q[1,0],q[2,0],q[3::3,0],q[4::3,0]]
    return np.r_[turn@old['Gp']*1.02,[0.,0.,0.],seed]
class Fit(Grip):
    def __init__(self):
        super().__init__('B')
        P,iv,W=cloud('B','.L')
        self.P=P.astype(float);self.ids=iv;self.weights=W.astype(float)
        self.vi=np.argmax(W,axis=1)
        self.j=iv[np.arange(len(P)),self.vi]
        self.group=np.maximum(-1,(self.j-27)//3)
        self.choose(np.arange(len(P)))
        self.basis=fixed
    def inspect(self,x):
        self.choose(np.arange(len(self.P)))
        p,h,R=self.points(x);d=diskdist(p)
        inds=[np.where(self.G==j)[0][d[self.G==j].argmin()] for j in range(5)]
        print('wrist',x[:3].round(2),'R',R.round(2),'per',d[inds].round(3),'nearest',p[inds].round(3),'control',x[6:].round(2))
        return p,d,inds
def solve():
    a=Fit()
    ref=initial();x=ref.copy()
    base,d,idx=a.inspect(x)
    for k in range(3):
        a.choose(np.unique(np.r_[np.arange(0,len(a.P),65),np.argsort(d)[:320],idx]))
        def loss(x):
            p,h,R=a.points(x);dd=diskdist(p)
            radius=norm(p[:,[0,2]])
            per=[(p[a.G==j,1]*(-1 if j==0 else 1)+(.064 if j else -.064)-.47+np.maximum(0,radius[a.G==j]-7.95)*2.).min() for j in range(3)]
            # Stabilize the opposing fingertips. Keep pads in their intended half-space.
            distance=np.array([dd[a.G==j].min() for j in range(5)])
            thumb=p[a.G==0]
            target=np.array([-4.8,-.539,-5.48])
            return np.r_[(x[:3]-ref[:3])*.65,x[3:6]*.081,(x[6:]-ref[6:])*.034,
                np.minimum(0,dd-.015)*6.,distance*[24,22,13,1.4,.58],
                np.minimum(0,-p[:,0]-1.06)*2.4,np.minimum(0,-p[:,2]-.75)*1.1,
                norm(thumb-target).min()*2.3,
                np.maximum(0,h[29,1]+.74)*4.,np.minimum(0,h[32,1]-.45)*4.,
                np.maximum(0,per)*.03]
        res=least_squares(loss,x,max_nfev=38,ftol=1.e-5,xtol=1.e-5,bounds=(
          np.r_[[-16,-12,-16],[-42]*3,[-46,-36,-45,-25,-22],[-18]*4,[-9]*4],
          np.r_[[-3,-2,-3],[42]*3,[50,41,40,60,47],[56]*4,[70]*4]))
        x=res.x; base,d,idx=a.inspect(x)
    np.savez(here/'fit.npz',x=x,R=matrix(x[3:6])@fixed)
if __name__=='__main__':solve()
