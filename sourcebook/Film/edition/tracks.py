"""Frame-domain data checks, sign-continuous quaternion reduction, transform factorisation."""
from pathlib import Path
import numpy as np,hashlib
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
END=27072
FPS=60
SOURCES={'Y':('rig/Rig.blend','rig/Y'),'S':('rig/Rig.blend','rig/seat/Y_seat'),
         'R':('rig/Rig.blend','rig/R'),'T':('male/T.blend','male/T'),'W':('costume/W.blend','costume/W'),
         'G':('summer/couture/Summer.blend','summer/couture/G'),'B':('summer/couture/Summer.blend','summer/couture/B')}
TAGS='YSRTWGB'
LABELS=dict(zip(TAGS,['森川由绮','由绮 · 钢琴','绪方理奈','藤井冬弥','理奈 · 病室','由绮 · 回忆','冬弥 · 回忆']))
TOL={'seat':.000016,'position':.0014,'scale':.000004,'bone':.000070,'world':.000012,'mic':.000046}
def sha(path):
    h=hashlib.sha256()
    with open(path,'rb') as stream:
        for block in iter(lambda: stream.read(1024*1024),b''):h.update(block)
    return h.hexdigest()
def actor(tag):
    path,stem=SOURCES[tag]
    src='Y' if tag=='S' else tag
    meta='rig/Y.rest.npz' if tag=='S' else stem+'.rest.npz'
    with np.load(ROOT/meta,allow_pickle=False) as z:d=dict(z)
    with np.load(ROOT/(stem+'.npz'),allow_pickle=False) as z:
        for k in ('bone_names','parents','rest','tails'):
            if not np.array_equal(z[k],d[k]):raise ValueError(f'{tag}: geometry and skeleton disagree on {k}')
        d['vertex_counts']=np.diff(z['vert_offsets']).astype(int)
        if tag=='T':d['vertex_counts']=np.array([d['vertex_counts'].sum()])
        d['meshes']=['RETOPO'] if tag=='T' else z['mesh_names'].tolist()
    assert len(d['bone_names'])==58 and len(set(d['bone_names']))==58
    assert len(d['meshes'])==len(set(d['meshes']))==len(d['vertex_counts'])
    d['skeleton']=ROOT/meta
    d['file']=ROOT/path;d['rig']=src+'.Rig';d['geo']=ROOT/(stem+'.npz')
    return d
def asset_hashes(src):
    return {src[k].relative_to(ROOT).as_posix():sha(src[k]) for k in ('file','geo','skeleton')}
def loadtake(file,tag):
    dims={'q':(58,4),'l':(3,),'world':(4,4),'mic':(4,4)}
    with np.load(file,allow_pickle=False) as z:
        frames=z[tag+'_f']
        assert frames.ndim==1 and np.all(np.isfinite(frames))
        assert np.all(frames==np.floor(frames)) and np.all((frames>=0)&(frames<END))
        f=frames.astype('i4')
        assert np.all(np.diff(f)>0),tag+' requires sorted, non-repeating film frames'
        n=len(f);d={'f':f}
        for suffix,sh in dims.items():
            x=z[tag+'_'+suffix]
            if not n and not x.size:x=x.reshape((0,)+sh)
            assert x.shape==(n,)+sh,(tag,suffix,x.shape)
            assert np.isfinite(x).all(),(tag,suffix,'nonfinite')
            d[suffix]=np.array(x,dtype='f8',order='C')
        if tag=='S':
            seat=z['S_seat'] if 'S_seat' in z else np.ones(n)
            assert seat.shape==(n,) and np.isfinite(seat).all() and np.all((seat>=0)&(seat<=1)), 'S_seat must be [N] in [0,1]'
            d['seat']=seat.astype('f8')
        lengths=np.linalg.norm(d['q'],axis=2,keepdims=True)
        assert np.all(lengths>1e-6),tag+' zero quaternion'
        d['q']/=lengths
        d['show']=np.any(d['mic']!=0,axis=(1,2))
        for m in [d['world'],d['mic'][d['show']]]:
            assert np.max(abs(m[:,3]-[0,0,0,1]),initial=0)<1.e-5,tag+' invalid affine bottom row'
    return d
def spans(f):
    if not len(f):return []
    cuts=np.r_[0,np.flatnonzero(np.diff(f)!=1)+1,len(f)]
    return [[int(f[a]),int(f[b-1])] for a,b in zip(cuts,cuts[1:])]
def visibility(f):
    alive=np.zeros(END,'i1');alive[f]=1
    keys=np.r_[0,np.flatnonzero(np.diff(alive)!=0)+1]
    return keys,1-alive[keys]
def cutmask(f):
    table=[round(float(line.split()[0])*FPS) for line in (ROOT/'cuts'/'film.txt').read_text('utf-8-sig').splitlines() if line.strip()]
    return np.r_[True,(np.diff(f)!=1)|np.isin(f[1:],table)]
def normalized(q):
    return q/np.maximum(np.linalg.norm(q,axis=-1,keepdims=True),1.e-20)
def continuity(q):
    q=normalized(np.asarray(q,dtype='f8'))
    sign=np.where(np.einsum('ij,ij->i',q[1:],q[:-1])<0,-1,1)
    q[1:]*=np.cumprod(sign)[:,None]
    if q[0,0]<0:q*=-1
    return q
def distance(x,y,rot=False):
    if rot:
        # Compare unit quaternions on S3. Metric is the angle in radians.
        z=normalized(y)
        dot=np.einsum('ij,ij->i',x,z)
        chord=np.linalg.norm(x-z*np.where(dot<0,-1.,1.)[:,None],axis=1)
        return 4*np.arcsin(np.minimum(.5*chord,1.))
    return np.linalg.norm(x-y,axis=1)
def reduce_keys(f,x,breaks,tol,rot=False):
    """Split at the worst integer sample. Every clip endpoint is protected."""
    n=len(f)
    if not n:raise ValueError('empty track')
    if np.all(x==x[:1]):return np.array([0]),0.
    if tol==0:return np.arange(n),0.
    stops=np.r_[breaks[1:],True]; keep=breaks|stops
    for depth in range(40):
        keys=np.flatnonzero(keep)
        j=np.flatnonzero(~keep)
        if not len(j):return keys,0.
        k=np.searchsorted(keys,j)
        a=keys[k-1];b=keys[k]
        u=((f[j]-f[a])/(f[b]-f[a]))[:,None]
        err=distance(x[j],x[a]+u*(x[b]-x[a]),rot)
        # A continuous span longer than half a turn cannot be keyed as antipodes.
        if rot:err[np.einsum('ij,ij->i',x[a],x[b])<-.993]=10.
        starts=np.r_[0,1+np.flatnonzero(np.diff(k))]
        worst=np.maximum.reduceat(err,starts)
        bad=worst>tol
        if not np.any(bad):return keys,float(worst.max(initial=0.))
        bucket=np.cumsum(np.r_[True,np.diff(k)!=0])-1
        which=np.flatnonzero((err==worst[bucket])&bad[bucket])
        chosen=which[np.r_[True,np.diff(k[which])!=0]]
        select=j[chosen]
        if depth>16:select=(a[chosen]+b[chosen])//2
        keep[select]=True
    return np.arange(n),0.
def qmat(q):
    w,x,y,z=np.moveaxis(normalized(q),-1,0)
    R=np.stack([1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w),2*(x*y+z*w),
              1-2*(x*x+z*z),2*(y*z-x*w),2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)],-1)
    return R.reshape(q.shape[:-1]+(3,3))
def matq(R):
    # Use the largest diagonal term. No trace singularity at 180 degrees.
    m=np.empty((len(R),4,4))
    a,b,c=R[:,0,0],R[:,1,1],R[:,2,2]
    m[:,0,0]=1+a+b+c;m[:,1,1]=1+a-b-c;m[:,2,2]=1-a+b-c;m[:,3,3]=1-a-b+c
    m[:,0,1]=m[:,1,0]=R[:,2,1]-R[:,1,2]
    m[:,0,2]=m[:,2,0]=R[:,0,2]-R[:,2,0]
    m[:,0,3]=m[:,3,0]=R[:,1,0]-R[:,0,1]
    m[:,1,2]=m[:,2,1]=R[:,0,1]+R[:,1,0]
    m[:,1,3]=m[:,3,1]=R[:,0,2]+R[:,2,0]
    m[:,2,3]=m[:,3,2]=R[:,1,2]+R[:,2,1]
    return continuity(m[np.arange(len(R)),np.argmax(np.diagonal(m,axis1=1,axis2=2),axis=1)])
def factor(m):
    """T·R·S; append a local V rotation on sheared frames via a proper SVD."""
    x=m[:,:3,:3]
    scale=np.linalg.norm(x,axis=1)
    scale[:,0]*=np.where(np.linalg.det(x)<0,-1.,1.)
    R=x/np.where(abs(scale[:,None])>1.e-12,scale[:,None],1.)
    V=np.tile(np.eye(3),(len(x),1,1))
    bad=np.max(abs(R.transpose(0,2,1)@R-np.eye(3)),axis=(1,2))>8.e-7
    if bad.any():
        U,d,H=np.linalg.svd(x[bad])
        flip=np.where(np.linalg.det(U)<0,-1.,1.)
        U[:,:,0]*=flip[:,None];d[:,0]*=flip
        flip=np.where(np.linalg.det(H)<0,-1.,1.)
        H[:,0,:]*=flip[:,None];d[:,0]*=flip
        R[bad]=U;scale[bad]=d;V[bad]=H
    q=matq(R);p=matq(V)
    error=np.abs((qmat(q)*scale[:,None])@qmat(p)-x).max(initial=0.)
    if error>max(1e-5,1e-6*np.abs(x).max(initial=0.)):raise ValueError('transform decomposition loss')
    return m[:,:3,3],q,scale,p,bool(bad.any())
