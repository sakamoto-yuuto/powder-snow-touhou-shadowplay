"""Static lower-body fit in centimetres. Rotation arrays are local delta matrices."""
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation as R
home=Path(__file__).resolve().parent
def source():
    with np.load(home.parent/'Y.npz') as f:return dict(f)
def unit(v):return v/np.linalg.norm(v)
def align(src,dst):
    a,b=map(unit,(src,dst))
    v=np.cross(a,b)
    return R.from_rotvec(unit(v)*np.arctan2(np.linalg.norm(v),a@b)).as_matrix()
def setup(d,height=61.55):
    names=d['bone_names'].tolist()
    mat=d['rest'].astype('f8')
    p={k:m[:3,3] for k,m in zip(names,mat)}
    root=np.array([0.,41.5,height-87.4])
    basis=np.repeat(np.eye(4,dtype='f8')[None],len(mat),axis=0)
    basis[0,:3,3]=root
    joints={}
    for s,suf in [(1,'.L'),(-1,'.R')]:
        names3=['thigh'+suf,'shin'+suf,'foot'+suf]
        A,B,C=[p[x] for x in names3]
        hip=A+root
        kx=s*4.45+2.4
        ax=s*4.45+5.8
        dy=3.25+(-s)*1.35
        kz=C[2]+np.sqrt(np.sum((C-B)**2)-(kx-ax)**2-dy**2)
        ky=hip[1]-np.sqrt(np.sum((B-A)**2)-(kx-hip[0])**2-(kz-hip[2])**2)
        knee=np.array([kx,ky,kz])
        ankle=np.array([ax,ky+dy,C[2]])
        joints[suf]=np.stack([hip,knee,ankle])
        Q1=align(B-A,knee-hip)
        Q2=align(C-B,ankle-knee)
        Q3=R.from_euler('z',5.+s*2,degrees=True).as_matrix()
        for n,u,v in zip(names3,(np.eye(3),Q1,Q2),(Q1,Q2,Q3)):
            k=names.index(n)
            b=mat[k,:3,:3]
            basis[k,:3,:3]=R.from_matrix(b.T@u.T@v@b).as_matrix()
    return root,basis,joints
def fk(d,basis):
    M=d['rest'].astype('f8')
    inv=np.linalg.inv(M)
    v=np.empty_like(M)
    for i,parent in enumerate(d['parents']):
        v[i]=(np.eye(4) if parent<0 else v[parent])@M[i]@basis[i]@inv[i]
    return v
def skin(d,mats,mask=None):
    if mask is None:mask=slice(None)
    p=d['verts'][mask].astype('f8')
    out=np.zeros_like(p)
    for i in range(4):
        w=d['weights'][mask,i]
        idx=w>0
        T=mats[d['ids'][mask,i][idx]]
        out[idx]+=w[idx,None]*(np.einsum('ijk,ik->ij',T[:,:3,:3],p[idx])+T[:,:3,3])
    return out
def meshes(d,part=None):
    for k,n in enumerate(d['mesh_names']):
        if part is not None and d['mesh_parts'][k]!=part:continue
        v,w=d['vert_offsets'][k:k+2];e,f=d['tri_offsets'][k:k+2]
        yield str(n),slice(v,w),d['tris'][e:f].astype('i')-v
if __name__=='__main__':
    d=source()
    root,basis,joints=setup(d)
    print('root',root,'joints',joints)
    for n,m in zip(d['bone_names'],basis):
        if not np.allclose(m,np.eye(4)):
            print(n,R.from_matrix(m[:3,:3]).as_euler('xyz',degrees=True).round(4))
    m=fk(d,basis)
    for n,sl,t in meshes(d,6):
        p=skin(d,m,sl)
        print(n,p.min(0).round(3),p.max(0).round(3))
        if 'Leg and' in n:
            for y in range(0,47,2):
                q=p[(abs(p[:,1]-y)<.85)&(p[:,2]>43)]
                if len(q):print(y,q.min(0).round(2),q.max(0).round(2))
            q=p[p[:,1]>=27]
            print('bench clearance',min(q[:,2])-49,'front edge',p[p[:,1]>=26.5,2].min()-49)
