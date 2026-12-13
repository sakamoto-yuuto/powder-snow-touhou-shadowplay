"""Solve the second-hand contact directly against the free section of the microphone."""
from contact import *
from phrasing import unitHand,palmFrame
from scipy.optimize import least_squares
from scipy.spatial import cKDTree
TAG='Y'
def sdf(local):
    r=np.hypot(local[:,0],local[:,1]);z=local[:,2]
    w=np.interp(z,[-8.6,-8.46,-8.02,-7.77,-7.65,-7.32,-7.21,-6.94,-6.79,-6.61,4.26,4.56,5.49,5.77,6.05,6.32,6.48,6.67],[.54,.71,.74,.916,.97,.97,.96,1.012,1.035,1.035,1.446,1.54,1.54,1.61,1.79,1.79,1.73,1.65])
    return np.minimum(np.maximum(r-w,np.maximum(z-6.67,-8.6-z)),np.hypot(r,z-8.45)-2.565)
def lap():
    mech=chunks(TAG)
    p=sing(352.98,TAG);p.world=np.linalg.inv(p.mic)
    q,u=skin(p); a=d.evaluate(mech['hand.R'],q,u)
    tree=cKDTree(a.v)
    # Use actual hand vertices in a neutral wrist frame, through the same FK as display.
    p=Pose(TAG);p.mic=p.world.copy();p.breeze=(0,0,0)
    k=mech['hand.L']
    geom=k.v
    ids=k.ids[:,0].astype(int)
    sel=(ids>=27)&(ids<=41)
    label=np.where(sel,1+(ids-27)//3,0)
    valid=np.isin(ids,[9,*range(27,42)])
    ref=unitHand(TAG)
    h=p.r.h[9]
    hold=palmFrame(V(.66,-.64,-.393),V(-.34,-.77,.45))
    def pose_vars(x):
        angle=Rotation.from_euler('XYZ',x[3:6],degrees=True).as_matrix()
        W=hold@angle@ref.T
        return W,mat(W,x[:3]-W@h)
    def inputs(x):
        e=np.zeros((15,3))
        e[0]=x[6:9]
        e[1]=[x[9],0,x[10]]
        e[2,0]=.64*x[9]
        for j in range(4):
            e[3+j*3:6+j*3,0]=x[11+j*4:14+j*4]
            e[3+j*3,2]=x[14+j*4]
        return Rotation.from_euler('XYZ',e,degrees=True).as_matrix()
    def parts(x):
        W,B=pose_vars(x)
        p.B[27:42,:3,:3]=inputs(x)
        p.refresh()
        M=B@p.skin
        return M[[9,*range(27,42)],:3,:]
    def xyzmask(ix):
        v=np.c_[geom[ix],np.ones(len(ix))]
        i=k.ids[ix];w=k.w[ix]
        ii=np.where((i>=27)&(i<=41),i.astype(int)-26,0)
        coeff=np.zeros((len(ix),16,4))
        for j in range(4):
            coeff[np.arange(len(ix)),ii[:,j]]+=w[:,j,None]*v
        co=coeff.reshape(len(ix),-1)
        return lambda x:co@parts(x).transpose(0,2,1).reshape(-1,3)
    x0=V(-8.42,10.24,-2.43, 0.,0.,0., -2,-8.,19.,8.,5.,  9.,12.,5.,2., 12.,15.,7.,1., 15.,20.,9.,0., 17.,25.,11.,-2.)
    scale=V(1.53,1.45,1.13,10.,9.,10., 15.,11.,16.,10.,5., *([9.,10.,5.,2.5]*4))
    allix=np.flatnonzero(valid)
    full=xyzmask(allix)
    def solve(x,ix,it):
        labels=label[ix]
        sort=np.argsort(labels); start=np.r_[0,np.cumsum(np.bincount(labels))[:-1]]
        fn=xyzmask(ix)
        def residual(x,out=False):
            v=fn(x); g=sdf(v)
            minimum=np.minimum.reduceat(g[sort],start)
            # Keep the opposing thumb and wrapped fingers entirely below the gripping hand.
            air=np.maximum.reduce([-1.25-v[:,2],v[:,1]-3.93,-v[:,1]-4.75,v[:,0]-3.5])
            sep=np.minimum.reduceat(air[sort],start)
            if out:return minimum,sep
            return np.r_[(x-x0)/scale,(minimum-V(2.,.17,.068,.071,.115,.34))*V(.18,4.3,17.,16.,8.,3.5),
                         np.minimum(minimum-.047,0)*165.,np.minimum(sep-.19,0)*34.]
        sol=least_squares(residual,x,x_scale=scale,diff_step=.00003,max_nfev=it,bounds=(x0-2.3*scale,x0+2.3*scale),ftol=1.e-6)
        v=full(sol.x); gap=sdf(v)
        air=np.maximum.reduce([-1.25-v[:,2],v[:,1]-3.93,-v[:,1]-4.75,v[:,0]-3.5])
        print(round(sol.cost,3),sol.nfev,sol.x[:6].round(3), np.array(residual(sol.x,True)).round(3).tolist(),gap.min(),tree.query(v)[0].min(),flush=True)
        return sol.x,np.unique(np.r_[allix[::29],allix[(gap<.26)|(air<.42)]])
    x=x0
    ix=allix[::20]
    for it in [52,32,24,18]:
        x,ix=solve(x,ix,it)
    q,m=pose_vars(x)
    print('Solution',x.round(2), '\nPalm',q@ref)
    np.savez(HERE/'support.npz',w=x[:3],orient=q,skin=m,fingers=inputs(x),x=x)
if __name__=='__main__':lap()
