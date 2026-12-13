from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation as R
here=Path(__file__).resolve().parent
grip=dict(np.load(here/'../grip/Y.npz'))
prop=dict(np.load(here/'../props/mic.npz'))
rig=dict(np.load(here/'../rig/seat/Y_seat.npz'))
m=rig['rest'].astype(float)
inv=np.linalg.inv(m)
p=m[:,:3,3];ax=m[:,:3,:3];tail=rig['tails'].astype(float);parents=rig['parents']
iv=dict(np.load(here/'../ivory/Q.npz'))
def q2r(q):
 return R.from_quat(np.roll(q.reshape(-1,4),-1,axis=-1)).as_matrix().reshape(q.shape[:-1]+(3,3))
def r2q(A):
 q=np.roll(R.from_matrix(A.reshape(-1,3,3)).as_quat(),1,axis=-1).reshape(A.shape[:-2]+(4,))
 if q.ndim>=2:
  s=np.where(np.sum(q[1:]*q[:-1],axis=-1)>0,1,-1)
  q[1:]*=np.cumprod(s,axis=0)[...,None]
 return q
def FK(q,loc=None):
 B=np.broadcast_to(np.eye(4),q.shape[:-1]+(4,4)).copy()
 B[...,:3,:3]=q2r(q)
 if loc is not None:B[...,0,:3,3]=loc
 T=m@B@inv
 for i,j in enumerate(parents):
  if j!=-1:T[...,i,:,:]=T[...,j,:,:]@T[...,i,:,:]
 return T
def mv(A,v):return np.einsum('...ij,...j->...i',A,v)
def transform(A,v):return mv(A[...,:3,:3],v)+A[...,:3,3]
def tr(A):return A.swapaxes(-1,-2)
def norm(a):return np.linalg.norm(a,axis=-1)
def unit(a):return a/np.maximum(1e-9,norm(a))[...,None]
def dot(a,b):return np.sum(a*b,axis=-1)
def rot(a,x):
 x=np.asarray(x);return R.from_rotvec((a*np.deg2rad(x[...,None])).reshape(-1,3)).as_matrix().reshape(x.shape+(3,3))
ex,ey,ez=np.eye(3)
def rx(x):return rot(ex,x)
def ry(x):return rot(ey,x)
def rz(x):return rot(ez,x)
rest_lips=np.array([.5,22.56,113.44])
stand=FK(grip['q'])
fixed=stand[16]@grip['mic']
fixed[:3,3]+=rest_lips-grip['mouth']
clip=transform(fixed,np.array([0.,0.,-6.90]))
base=np.array([55.,-16.,103.])
if __name__=='__main__':
 points={k:transform(fixed,prop[k]) for k in ['grip','head','tip','tail']}
 points.update(mic=fixed,clip=clip,base=base,mouth=rest_lips,axis=fixed[:3,2])
 for k,v in points.items():print(k,np.round(v,6))
 print('distance',norm(points['head']-rest_lips))
 print('wrist',transform(fixed@np.linalg.inv(grip['mic']),p[16]))
 np.savez(here/'fixed.npz',**{k:v.astype('f') for k,v in points.items()})
