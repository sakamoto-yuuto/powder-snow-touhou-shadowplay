"""Pure NumPy replayer independent from the inverse pose solver."""
from measure import *
def transform(T,P):return np.asarray(P)@T[:3,:3].T+T[:3,3]
def deform(D,q):
    q=q.astype('f8')
    w,x,y,z=(q/np.linalg.norm(q,axis=1,keepdims=True)).T
    K=np.repeat(np.eye(4)[None,:,:],len(q),axis=0)
    K[:,:3,:3]=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],
                [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],
                [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]]).transpose(2,0,1)
    R=D['rest'].astype('f8')
    S=R@K@np.linalg.inv(R)
    for j,p in enumerate(D['parents']):
        if p>=0:S[j]=S[p]@S[j]
    V=D['verts']
    U=np.zeros_like(V,dtype='f8')
    for j in range(4):
        idx=np.flatnonzero(D['weights'][:,j]>0)
        m=S[D['ids'][idx,j]]
        U[idx]+=D['weights'][idx,j,None]*(np.einsum('nij,nj->ni',m[:,:3,:3],V[idx])+m[:,:3,3])
    return U,S
def load(t):
    D=rig(t)
    with np.load(home/(t+'.npz')) as f:Q=dict(f)
    assert Q['q'].shape==(58,4) and Q['q'].dtype=='f4' and Q['mic'].shape==(4,4)
    V,G=deform(D,Q['q'])
    M=mic()
    C=G[16]@Q['mic']
    W=transform(C,M['verts'])
    assert np.max(np.abs(transform(C,M['tip'])-Q['tip']))<2.e-4
    return D,Q,V,G,M,C,W
