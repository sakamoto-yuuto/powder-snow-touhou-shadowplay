"""Refine right and left pad heights independently, accounting for asymmetric weights."""
from support import *
fit0=np.load(here/'support.npz')
class Right(Surface):
    def __init__(self):
        super().__init__()
        self.P,self.ids,self.weights=cloud('B','.R')
        self.P=self.P.astype(float);self.weights=self.weights.astype(float)
        self.vi=np.argmax(self.weights,axis=1)
        self.j=self.ids[np.arange(len(self.P)),self.vi]
        self.group=np.maximum(-1,(self.j-43)//3)
        self.choose(np.arange(len(self.P)))
    def deform(self,ctrl):
        b=self.b;F=np.diag([-1.,1.,1.])
        q=F@fingers2(ctrl)@F
        R=np.tile(I,(58,1,1));H=np.zeros((58,3))
        for j in range(43,58):
            i=b.parent[j];R[j]=R[i]@b.rel[j]@q[j-43]
            H[j]=H[i]+R[i]@b.delta[j]
        R[15]=tr(b.rel[16]);H[15]=-R[15]@b.delta[16]
        A=R@tr(b.R)
        offset=H-mv(A,b.H)
        P=np.einsum('ni,nijk,nk->nj',self.w,A[self.sk],self.p,optimize=True)+np.einsum('ni,nij->nj',self.w,offset[self.sk])
        H[27:42]=H[43:58]@F
        return P@F,H
def refine(obj):
    ref=fit0['x'].copy()
    obj.basis=matrix(ref[3:6]).T@fit0['R']
    x=ref.copy()
    for it in range(4):
        obj.choose(np.arange(len(obj.P)))
        P,h,W=obj.points(x)
        g=obj.G;r=norm(P[:,[0,2]])
        cost=np.where(g==0,-.535-P[:,1],P[:,1]-.407)
        at=[np.where((g==j)&(r<7.55))[0] for j in range(3)]
        light=np.array([cost[i].min() for i in at])
        physical=np.maximum(cost,r-8.28)
        print('iter',it,'active pad standoff mm',np.round(light*10,4),'shell min',physical.min().round(5))
        if it==3:break
        idx=np.unique(np.r_[np.argsort(physical)[:275],np.hstack([v[np.argsort(cost[v])[:48]] for v in at])])
        obj.choose(idx)
        def res(par):
            p,h,w=obj.points(par);r=norm(p[:,[0,2]])
            offset=np.where(obj.G==0,-.535-p[:,1],p[:,1]-.407)
            gaps=np.array([offset[(obj.G==j)&(r<7.55)].min() for j in range(3)])
            shell=np.maximum(offset,r-8.30)
            return np.r_[(par-ref)*np.r_[[1.3,1.0,1.3],[.055]*3,[.056]*5,[.04]*8,[.085]*4],
                (gaps-[.004,.0155,.0155])*35.,
                np.minimum(0,shell-.002)*7.,
                np.maximum(0,1.365-norm(h[[31,32]]-h[[34,35]]))*1.7]
        x=least_squares(res,x,max_nfev=30,ftol=1.e-5,xtol=1.e-6).x
    print('controls',x.round(3),'adjustment',(x-ref).round(3))
    return x,W
if __name__=='__main__':
    L,R=refine(Surface()),refine(Right())
    np.savez(here/'hands.npz',xL=L[0],xR=R[0],RL=L[1],RR=R[1])
