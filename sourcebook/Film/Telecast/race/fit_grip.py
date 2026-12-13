"""Fit a small forked branch to the character's individual finger surfaces once."""
import sys
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'look'))
from core import Pose, rig, unit, load, actors, V, rot, Rx, Ry, Rz

p=Pose('G')
m=load(actors['G']+'.npz')
i=next(i for i,s in enumerate(m['mesh_names']) if 'Hand.R.Skin' in s)
j,k=m['vert_offsets'][i:i+2]
v=m['verts'][j:k].astype(float)
ids=m['ids'][j:k]
w=m['weights'][j:k]
dom=ids[np.arange(len(ids)),w.argmax(1)]
take=(v[:,2]<52.3) & ((np.arange(len(v))%7)==0)
v,dom,w,ids=[a[take] for a in (v,dom,w,ids)]
idx=[np.nonzero(dom==i)[0] for i in [16]+list(range(43,58))]
print('sample',len(v),[len(i) for i in idx],flush=True)
A=p.r.rest[43:]
inv=p.r.inv[43:]
u=p.r.tail[49]-p.r.h[49]
root=V(-21.30,-1.60,49.43)
normal=unit(V(.786,.55,-.2))
axis=unit(V(.46,-.88,-.05))
low=unit(np.cross(axis,normal))
def unpack(x):
    t=x[:16]
    ctr=root+x[16]*normal+x[17]*low
    z=unit(axis+x[18]*normal+x[19]*low)
    return t,ctr,z

def placement(x):
    t,ctr,z=unpack(x)
    vals=np.delete(t,3)
    bends=np.radians(vals)
    c=np.cos(bends);s=np.sin(bends)
    B=np.tile(np.eye(4),(15,1,1))
    B[:,1,1]=c;B[:,2,2]=c
    B[:,1,2]=-s;B[:,2,1]=s
    B[0,:3,:3]=Rz(t[3])@B[0,:3,:3]@Ry(x[20])
    for j,f in enumerate((2.,.55,-.7,-2.1)): B[3+3*j,:3,:3]=Rz(f)@B[3+3*j,:3,:3]
    bone=A@B@inv
    bone[1::3]=bone[0::3]@bone[1::3]
    bone[2::3]=bone[1::3]@bone[2::3]
    return ctr,z,bone

def eval_mesh(x):
    ctr,z,bone=placement(x)
    p.skin[43:]=bone
    M=np.einsum('ij,ijkl->ikl',w,p.skin[ids,:3])
    dest=np.einsum('ijk,ik->ij',M[:,:,:3],v)+M[:,:,3]
    diff=dest-ctr
    d=np.sum(diff*diff,axis=1)-(diff@z)**2
    return np.array([np.sqrt(d[u].min()) for u in idx])

init=np.array([9.,13.,34.,-22., 56.,81.,43., 57.,83.,44., 55.,80.,43., 51.,75.,40.,0.,0.,0.,0.,90.])
scale=np.array([14,18,14,16,11,13,10,10,13,10,10,13,10,12,14,11,.35,.47,.22,.12,29.])
# Distal phalanges tuck down against the palm; the middle and proximal
# sections of the thumb and all four fingers bear the handle.
def cost(x):
    dist=eval_mesh(x)
    tol=np.array([.018,.23,.13,.12, .024,.024,.045, .024,.024,.045,.024,.024,.045,.024,.024,.045])
    d=dist-.593
    tails=np.einsum('ijk,ik->ij',p.skin[43:,:3,:3],p.r.tail[43:])+p.skin[43:,:3,3]
    heads=np.einsum('ijk,ik->ij',p.skin[43:,:3,:3],p.r.h[43:])+p.skin[43:,:3,3]
    fingers=(heads[:,None,:]+np.array([0.,.25,.5,.75])[:,None]*(tails-heads)[:,None,:]).reshape((5,12,3))
    sep=np.linalg.norm(fingers[:1,:,None,:]-fingers[1:,None,:,:],axis=-1)
    adj=np.linalg.norm(fingers[1:-1,4:,None,:]-fingers[2:,None,4:,:],axis=-1)
    target=np.array([-18.96,-1.5,49.9])
    return np.concatenate([d/np.where(d<0,.009,tol), (x-init)/scale, (tails[2]-target)/.25,
                            np.minimum(0,sep-.991).ravel()/.035,np.minimum(0,adj-.74).ravel()/.055])
print('start',eval_mesh(init).round(3),flush=True)
a=least_squares(cost,init,bounds=(init-2*scale,init+2*scale),max_nfev=90)
print('solved',a.nfev,a.cost,flush=True)
print('params',a.x.round(6).tolist())
print('radial',eval_mesh(a.x).round(4))
print('ctr, z',*[q.round(6).tolist() for q in placement(a.x)[:2]])
for j in range(43,58,3):
 print(j,np.array([p.pt(b) for b in range(j,j+3)]+[p.pt(j+2,p.r.tail[j+2])]).round(3))
