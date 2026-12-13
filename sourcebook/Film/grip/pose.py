"""Common V18 kinematics and microphone envelope. Rotations use x,y,z intrinsic Euler only while solving."""
from measure import *
from scipy.spatial.transform import Rotation
from scipy.optimize import least_squares
def unit(v):return v/np.linalg.norm(v)
def rotation(e):return Rotation.from_euler('XYZ',np.asarray(e),degrees=True).as_matrix()
def quat(e):return np.roll(Rotation.from_euler('XYZ',np.asarray(e),degrees=True).as_quat(),1,axis=-1)
def skin(D,q):
    k=D['rest'].astype('f8');local=np.repeat(np.eye(4)[None],len(k),0)
    local[:,:3,:3]=Rotation.from_quat(np.roll(q,-1,axis=-1)).as_matrix()
    G=k@local@np.linalg.inv(k)
    for j,pa in enumerate(D['parents']):
        if pa>=0:G[j]=G[pa]@G[j]
    return G
def points(D,S,ix):
    I=D['ids'][ix];W=D['weights'][ix];V=D['verts'][ix]
    out=np.zeros_like(V,dtype=float)
    for k in range(4):
        m=S[I[:,k]]
        out+=W[:,k,None]*(np.einsum('ijk,ik->ij',m[:,:3,:3],V)+m[:,:3,3])
    return out
def convert(T,P):return np.asarray(P)@T[:3,:3].T+T[:3,3]
def mat(R,P):
    m=np.eye(4)
    m[:3,:3]=R;m[:3,3]=P
    return m
def frame(a,v):
    z=unit(a);x=unit(v-z*(z@v))
    return np.column_stack((x,np.cross(z,x),z))
def handle(t):
    return np.interp(t,[-8.6,-8.46,-8.02,-7.77,-7.65,-7.32,-7.21,-6.94,-6.79,-6.61,4.26,4.56,4.68,4.78,4.96,5.35,5.49,5.77,6.05,6.32,6.48,6.67],[.54,.71,.74,.916,.97,.97,.96,1.012,1.035,1.035,1.446,1.54,1.54,1.47,1.45,1.53,1.54,1.61,1.79,1.79,1.73,1.65])
def sdf(local):
    r=np.hypot(local[:,0],local[:,1]);z=local[:,2]
    return np.minimum(np.maximum(r-handle(z),np.maximum(z-6.67,-8.6-z)),np.hypot(r,z-8.45)-2.565)
def hand_ids(D,tag,nails=True):
    out=[]
    for j,n in enumerate(D['mesh_names']):
        if n.startswith(tag+'.Hand.R.') and ('Nail' in n and nails or 'Skin' in n or 'Glove' in n):
            out.extend(range(*D['vert_offsets'][j:j+2]))
    return np.array(out,'i')
def homeframe(D):return mat(D['rest'][49,:3,:3],D['rest'][16,:3,3])
def mouth(D):
    i=next(j for j,n in enumerate(D['mesh_names']) if 'Half smile' in n)
    p=D['verts'][slice(*D['vert_offsets'][i:i+2])]
    return p[np.abs(p[:,0])<.15].mean(0).astype('f8')
def finger(x):
    e=np.zeros((58,3))
    e[43]=x[0:3]
    e[44]=[x[3],0,x[4]]
    e[45]=[x[5],0,x[6]]
    for j in range(4):
        k=7+4*j
        e[46+3*j:49+3*j,0]=x[k:k+3]
        e[46+3*j,2]=x[k+3]
    return e
def attachment(D,x):
    z=unit(np.r_[1.,x[25:27]])
    center=np.r_[0.,x[23:25]]-z*x[27]
    return homeframe(D)@mat(frame(z,np.array([0.,1,0])),center)
def reduced(D,ix):
    idx=D['ids'][ix];w=D['weights'][ix];v=np.c_[D['verts'][ix],np.ones(len(ix))]
    rel=np.where(idx<43,0,idx.astype(int)-42)
    A=np.zeros((len(v),16,4),'f8')
    for i in range(4):A[np.arange(len(v)),rel[:,i],:]+=w[:,i,None]*v
    h=A.reshape(len(v),-1)
    def evaluate(S):
        t=S[[16,*range(43,58)]]
        return h@t[:,:3,:].transpose(0,2,1).reshape(-1,3)
    return evaluate
def init(tag):
    return np.array([35,6,-24,12,-5,13,-4, 35,46,31,-2, 40,50,35,1, 44,48,36,1, 46,52,32,3, 7.78,1.6 if tag=='Y' else 1.27,-.08,-.037,2.0 if tag=='Y' else 1.56],float)
def fit(tag):
    D=rig(tag);ix=hand_ids(D,tag);basis=homeframe(D)
    x0=init(tag)
    scale=np.r_[14,16,16,20,11,18,8,np.tile([13.,16.,14.,4.],4),.46,.38,.119,.126,.84]
    lo=np.r_[0,-46,-67,-12,-24,-18,-22,np.tile([2,14,3,-8],4),6.60,.85,-.47,-.32,.2]
    hi=np.r_[82,55,20,53,35,65,22,np.tile([78,96,78,9],4),9.4,2.38,.39,.32,3.6]
    goal=np.r_[.024,.42,.12,.035,np.tile([.09,.055,.042],4)]
    contact=np.r_[26,.3,2.,18.,np.tile([3.,13.,17.],4)]
    def subproblem(samples,x,niter):
        jj=ix[samples];fn=reduced(D,jj)
        group=np.where(D['ids'][jj,0]<43,0,D['ids'][jj,0]-42)
        order=np.argsort(group)
        count=np.bincount(group,minlength=16)
        assert count.min()>0
        off=np.r_[0,np.cumsum(count)[:-1]]
        def residual(xx,diag=False):
            e=finger(xx)
            G=skin(D,quat(e))
            world=fn(G)
            pose=attachment(D,xx)
            loc=(world-pose[:3,3])@pose[:3,:3]
            gap=sdf(loc)
            min_gap=np.minimum.reduceat(gap[order],off)
            if diag:return gap,min_gap
            # Interdigital clearance from segment centre-lines. Full triangle checks follow.
            kn=np.vstack([convert(G[j],D['tails'][j]) for j in range(43,58)]).reshape(5,3,3)
            spacing=np.linalg.norm(np.diff(kn[1:],axis=0),axis=2)
            proximity=np.linalg.norm((kn[0,1:,None]-kn[1]),axis=2)
            return np.r_[(xx-x0)/scale,(min_gap-goal)*contact,np.minimum(0,min_gap-.021)*112.,
                         np.minimum(0.,spacing-np.array([1.41,1.29,1.18])).ravel()*28,
                         np.minimum(0.,proximity-1.62).ravel()*22]
        if niter:
            r=least_squares(residual,x,bounds=(lo,hi),x_scale=scale,diff_step=1.e-5,
                        max_nfev=niter,ftol=1e-6,xtol=1e-6)
            x=r.x
            print(tag,'sampled',len(jj),r.nfev,round(r.cost,3),'solution',x.round(3),flush=True)
        gaps,vec=residual(x,True)
        print(tag,'minimum by joint',vec.round(4),'inside',np.sum(gaps<0),flush=True)
        return x,gaps
    x,delta=subproblem(np.arange(0,len(ix),17),x0,60)
    for _ in range(3):
        _,g=subproblem(np.arange(len(ix)),x,0)
        selected=np.unique(np.r_[np.arange(0,len(ix),22),np.where(g<.108)[0]])
        x,_=subproblem(selected,x,34)
    _,g=subproblem(np.arange(len(ix)),x,0)
    np.save(home/(tag+'.fit.npy'),x)
    return x
if __name__=='__main__':
    for t in 'YR':fit(t)
