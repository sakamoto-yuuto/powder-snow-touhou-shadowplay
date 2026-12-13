"""Calibrate the hand-to-paper contact on skinned V18 hand clouds in medal space."""
from fk import *
from scipy.optimize import least_squares
def fingers(ctrl,s=1):
    # Thumb abduction and opposition, then common proximal and distal bends.
    q=np.empty((15,3,3))
    q[0]=pose(ctrl[0],s*ctrl[1],s*ctrl[2])
    q[1]=rx(ctrl[3]);q[2]=rx(ctrl[4])
    for j in range(4):
        i=3+3*j
        q[i]=rx(ctrl[5+j])
        q[i+1]=rx(ctrl[9+j])
        q[i+2]=rx(.58*ctrl[9+j])
    return q
def diskdist(p):
    a=norm(p[:,[0,2]])-8.20
    b=abs(p[:,1]+.064)-.469
    return np.hypot(np.maximum(a,0),np.maximum(b,0))+np.minimum(0,np.maximum(a,b))
class Grip:
    def __init__(self,r):
        self.r=r
        g=r=='G';self.g=g
        b=self.b=Rig(r,1)
        d=read('summer/'+r+'.npz')
        i=list(d['mesh_names']).index(r+' · Hand.L.Skin')
        sl=slice(*d['vert_offsets'][i:i+2])
        self.P=d['verts'][sl].astype(float);self.ids=d['ids'][sl].astype(int);self.weights=d['weights'][sl].astype(float)
        self.vi=np.argmax(self.weights,axis=1)
        self.j=self.ids[np.arange(len(self.vi)),self.vi]
        self.group=np.maximum(-1,(self.j-27)//3)
        self.choose(np.arange(0,len(self.P),32))
    def choose(self,ix):
        self.ix=ix
        self.p=self.P[ix]
        self.sk=self.ids[ix]
        self.w=self.weights[ix]
        self.G=self.group[ix]
    def deform(self,ctrl):
        b=self.b
        q=fingers(ctrl)
        R=np.tile(I,(58,1,1))
        H=np.zeros((58,3))
        for j in range(27,42):
            i=b.parent[j];R[j]=R[i]@b.rel[j]@q[j-27]
            H[j]=H[i]+R[i]@b.delta[j]
        R[8]=tr(b.rel[9]);H[8]=-R[8]@b.delta[9]
        A=R@tr(b.R)
        offset=H-mv(A,b.H)
        P=np.einsum('ni,nijk,nk->nj',self.w,A[self.sk],self.p,optimize=True)+np.einsum('ni,nij->nj',self.w,offset[self.sk])
        return P,H
    def points(self,x):
        p,h=self.deform(x[6:])
        R=matrix(x[3:6])@self.basis
        return x[:3]+p@R.T,x[:3]+h@R.T,R
    def solve(self):
        g=self.g
        start=[2,0,8,7,4,4,5,7,8,5,6,8,10]
        self.basis=aim(np.array([-.23,-.87,-.41]),np.array([.90,-.11,-.36])) if g else aim(np.array([.25,.86,.44]),np.array([-.80,-.10,.32]))
        home=np.r_[[7.6,7.9,8.05] if g else [-7.8,-8.14,-8.4],[0.,0.,0.],start]
        def fun(x):
            p,h,R=self.points(x)
            d=diskdist(p)
            per=[d[self.G==i].min() for i in range(5)]
            s=1 if g else -1
            p0=p[self.G==0]
            target=np.array([s*5.93,-.54,4.56*s])
            near=np.linalg.norm(p0-target,axis=1)
            m=np.minimum(0,d-.025)
            return np.r_[(x[:3]-home[:3])*.69,(x[3:6]-home[3:6])*.041,(x[6:]-home[6:])*.05,
                  m*4.7, np.array(per)*[19,13,8,1,.5],
                  np.minimum(0,s*p[:,0]-(3.48 if g else 2.7))*.76,
                  np.minimum(0,s*p[:,2]-.47)*2.3,
                  near.min()*(2.12 if g else .71),
                  np.maximum(0,-h[32,1]+.36)*1.58 if g else np.maximum(0,h[32,1]+.36)*1.58,
                  np.maximum(0, h[29,1]+.49)*1.65,
                  np.maximum(0,(3.1 if g else 1)-s*x[2])]
        x=home
        for k in range(3):
            opt=least_squares(fun,x,max_nfev=48,ftol=1e-4,xtol=1e-5,bounds=(
                np.r_[[-18]*3,[-100]*3,[-32,-32,-35,-20,-15],[-14]*4,[-8]*4],
                np.r_[[18]*3,[100]*3,[55,32,35,44,34],[32]*4,[50]*4]))
            x=opt.x
            self.choose(np.arange(len(self.P)))
            p,h,R=self.points(x)
            d=diskdist(p)
            ids=[np.where(self.G==j)[0][d[self.G==j].argmin()] for j in range(5)]
            print(self.r,k,opt.cost.round(3),x[:6].round(2),d[ids].round(3),p[ids].round(2))
            ix=np.unique(np.r_[np.arange(0,len(self.P),45),np.argsort(d)[:275],ids])
            self.choose(ix)
        print('wrist',x[:3],'matrix',R,'ctrl',x[6:])
        return x[:3],R,fingers(x[6:]),fingers(x[6:],-1)
if __name__=='__main__':
    out={}
    for r in 'GB':
        a,b,c,d=Grip(r).solve()
        out[r+'p']=a;out[r+'r']=b;out[r+'L']=c;out[r+'R']=d
    np.savez(home/'grips.npz',**out)
