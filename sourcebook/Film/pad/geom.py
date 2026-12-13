"""Centimetre-space helpers. Column vectors, local quaternion increments."""
import numpy as np
from scipy.spatial.transform import Rotation as Rot,Slerp
from pathlib import Path
HERE=Path(__file__).resolve().parent
rig=dict(np.load(HERE.parent/'costume/W.rest.npz'))
B=list(rig['bone_names'])
M=rig['rest'].astype('f8')
P=rig['parents']; Mi=np.linalg.inv(M)
T=rig['tails']
def norm(v):return np.linalg.norm(v,axis=-1)
def unit(v):return v/np.maximum(1e-12,norm(v))[...,None]
def mul(m,v):return np.einsum('...ij,...j->...i',m,v)
def xform(m,p):return mul(m[...,:3,:3],np.asarray(p))+m[...,:3,3]
def tx(rot=None,loc=None):
    shape=np.broadcast_shapes(*([np.shape(rot)[:-2]] if rot is not None else []),*([np.shape(loc)[:-1]] if loc is not None else []))
    m=np.broadcast_to(np.eye(4),shape+(4,4)).copy()
    if rot is not None:m[...,:3,:3]=rot
    if loc is not None:m[...,:3,3]=loc
    return m
def euler(x,y,z,axes='xyz'):
    p=np.stack(np.broadcast_arrays(x,y,z),-1)
    return Rot.from_euler(axes,p.reshape(-1,3),degrees=True).as_matrix().reshape(p.shape[:-1]+(3,3))
def basis(y,z):
    y,z=unit(np.asarray(y)),unit(np.asarray(z))
    x=unit(np.cross(y,z));zz=unit(np.cross(x,y))
    return np.stack(np.broadcast_arrays(x,y,zz),-1)
def fk(rot,loc=(0.,0.,0.)):
    mt=tx(rot)
    mt[...,0,:3,3]=loc
    local=M@mt@Mi
    for j,parent in enumerate(P):
        if parent>=0:local[...,j,:,:]=local[...,parent,:,:]@local[...,j,:,:]
    return local
def q_to_lbs(q,loc):
    R=Rot.from_quat(np.asarray(q)[...,[1,2,3,0]].reshape(-1,4)).as_matrix().reshape(q.shape[:-1]+(3,3))
    return fk(R,loc)
def skin(d,mats,a=0,b=None):
    ids=d['ids'][a:b];w=d['weights'][a:b];p=d['verts'][a:b]
    acc=np.zeros_like(p,dtype='f8')
    for j in range(4):
        valid=w[:,j]>0
        acc[valid]+=xform(mats[ids[valid,j]],p[valid])*w[valid,j,None]
    return acc
digits=('thumb','index','middle','ring','little')
GRIPS={
    'write':np.array([[-10,11,5],[24,43,13],[30,51,20],[43,54,20],[48,44,21]],float),
    'pinch':np.array([[5,13,0],[-4,4,0],[-5,4,0],[-5,3,0],[-6,7,3]],float),
    'soft':np.array([[2,4,3],[4,8,5],[7,11,4],[10,16,9],[13,17,11]],float),
    'reach':np.array([[1,1,2],[0,-1,0],[1,8,1],[3,13,6],[6,17,4]],float),
    'fist':np.array([[16,24,12],[56,74,35],[58,72,37],[60,73,36],[58,65,32]],float),
    'touch':np.array([[10,13,5],[0,0,0],[28,42,20],[39,46,20],[45,48,26]],float),
}
def fingers(side,angles):
    rot=np.broadcast_to(np.eye(3),angles.shape[:-2]+(58,3,3)).copy()
    for j,name in enumerate(digits):
        a=B.index(name+'.01.'+side)
        rot[...,a:a+3,:,:]=euler(angles[...,j,:],0,0)
    return rot
def hand(side,angles,d):
    m=fk(fingers(side,np.asarray(angles)))
    hi=B.index('hand.'+side)
    key=d['mesh_names'].tolist().index('W.Hand.'+side)
    a,b=d['vert_offsets'][key:key+2]
    p=xform(Mi[hi],skin(d,m,a,b))
    bone=d['ids'][a:b][np.arange(b-a),d['weights'][a:b].argmax(1)]
    digit=(bone.astype(int)-(hi==9 and 27 or 43))//3
    digit[digit<0]=-1
    return p,digit
if __name__=='__main__':
    for side in ['R','L']:
        m=Mi[B.index('hand.'+side)]@fk(fingers(side,GRIPS['write' if side=='R' else 'pinch']))
        print(side)
        for digit in digits:
            j=B.index(digit+'.01.'+side)
            print(digit,xform(m[j:j+3],T[j:j+3]).round(2))
