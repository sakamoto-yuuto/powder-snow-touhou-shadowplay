"""Solve for a cradle: thumb under the inscription and long fingers behind paper."""
from calibrate import *
from scipy.special import softmax
neutral=aim(np.array([.32,.862,.39]),np.array([-.72,-.11,.68]))
a=Fit();a.basis=neutral
def fingers2(c,s=1):
    q=fingers(c[:13],s)
    for j in range(4):q[3*j+3]=rz(c[13+j]*s)@q[3*j+3]
    return q
class Surface(Fit):
    def deform(self,ctrl):
        import grip
        prev=grip.fingers
        grip.fingers=fingers2
        try:return super().deform(ctrl)
        finally:grip.fingers=prev
a=Surface();a.basis=neutral@ry(-65.)
def nearest(P,G):
    D=diskdist(P)
    idx=[np.where(G==j)[0][D[G==j].argmin()] for j in range(5)]
    return D,idx
def calibrated():
    # Constrain the signed side for the whole digit rather than the nearest point only.
    ref=np.r_[[-9.75,-5.2,-8.9],np.zeros(3),[-7,-4,4,9,10,8,7,11,17,10,13,19,24,-2,0,2,4]]
    x=ref.copy()
    if 'refine' in sys.argv:
        x=np.load(here/'support.npz')['x'].copy();x[19:21]=[-1,2.]
    lo=np.r_[[-15,-12,-15],[-68,-84,-66],[-49,-51,-45,-27,-26],[-22]*4,[-12]*4,[-5,-5,-7,-9]]
    hi=np.r_[[-3,-1,-3],[68,84,66],[65,52,49,55,50],[60.]*4,[68.]*4,[5,5,7,9]]
    for it in range(5):
        ix=np.arange(0,len(a.P),110)
        if it>0:ix=np.unique(np.r_[ix,np.argsort(gap)[:300],idx,important])
        a.choose(ix)
        g=a.G
        groups=[g==j for j in range(5)]
        def residual(x):
            p,h,w=a.points(x)
            r=norm(p[:,[0,2]])
            side=np.where(g==0,-.538-p[:,1],p[:,1]-.411)
            away=np.maximum(side,r-8.38)
            target=np.array([[-4.82,-.54,-4.61],[-4.77,.412,-4.66],[-5.9,.412,-4.08]])
            inner=np.array([(abs(side[c])+np.maximum(0,r[c]-7.25)).min() for c in groups[:3]])
            reach=np.array([norm(p[groups[j]]-target[j]).min() for j in range(3)])
            per=np.array([away[c].min() for c in groups])
            trgt=np.array([[-5.35,-1.06,-4.8],[-5.46,1.01,-5.1],[-6.6,1.,-4.48]])
            return np.r_[(x-ref)*np.r_[[.44,.68,.5],[.041,.032,.04],[.039]*5,[.043]*8,[.093]*4],
                np.minimum(0,away-.004)*[1.,2.8,5.,6.,6.][it],
                per*[6,5,4,1,.43],
                np.maximum(0,1.39-norm(h[[31,32]]-h[[34,35]]))*15.,
                np.maximum(0,1.27-norm(h[[34,35,37,38]]-h[[37,38,40,41]]))*7.,
                (x[19]-x[20])*.28,
                inner*[28.,28.,17.],reach*[3.64,3.52,2.4],(h[[29,32,35]]-trgt).ravel()*.64,
                np.maximum(0,h[29,1]+.84)*6.,
                np.minimum(0,h[32,1]-.76)*6.,np.minimum(0,h[35,1]-.61)*4.,
                np.maximum(0,p[:,2]+.88)*.95,
                np.minimum(0,-p[:,0]-1.38)*1.85]
        res=least_squares(residual,x,max_nfev=74,ftol=2e-5,xtol=1e-5,bounds=(lo,hi))
        x=res.x
        a.choose(np.arange(len(a.P)))
        P,h,W=a.points(x);d,idx=nearest(P,a.G)
        gap=np.maximum(np.where(a.G==0,-.538-P[:,1],P[:,1]-.411),norm(P[:,[0,2]])-8.38)
        radius=norm(P[:,[0,2]])
        half=np.where(a.G==0,-.538-P[:,1],P[:,1]-.411)
        important=np.hstack([np.where(a.G==j)[0][np.argsort((abs(half)+np.maximum(0,radius-7.25))[a.G==j])[:55]] for j in range(3)])
        print(it,'cost',round(res.cost,3),'x',x.round(2),'R',W.round(2),'minimum',d[idx].round(3),'pos',P[idx].round(2),'gap',gap.min().round(3),'distal',h[[29,32,35,38,41]].round(2))
        np.savez(here/'support.npz',R=W,x=x)
if __name__=='__main__':calibrated()
