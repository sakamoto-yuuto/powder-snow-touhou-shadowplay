"""Blender background BVH tests on the original Y hand surfaces at selected poses."""
from mathutils.bvhtree import BVHTree
from mathutils import Quaternion
import numpy as np
import sys
from pathlib import Path
root=Path(__file__).resolve().parent
def arrays(file):
    with np.load(file) as z:return dict(z)
rig=arrays(root/'../../rig/seat/Y_seat.npz')
piano=arrays(root/'../../artkeys/piano.npz')
score=arrays(root/'../../artkeys/notes.npz')['press']
z=arrays(root/('candidate.npz' if (root/'candidate.npz').exists() else 'Q.npz'))
if 'Q2' in sys.argv:z=arrays(root/'Q2.npz')
rest=rig['rest'].astype(float);inv=np.linalg.inv(rest)
def tree(v,t):return BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
def hand(i,T):
    a,b=rig['vert_offsets'][i:i+2];lo,hi=rig['tri_offsets'][i:i+2]
    V=rig['verts'][a:b]
    points=np.zeros_like(V)
    for k in range(4):
        B=T[rig['ids'][a:b,k]]
        points+=rig['weights'][a:b,k,None]*(np.einsum('ijk,ik->ij',B[:,:3,:3],V)+B[:,:3,3])
    tri=rig['tris'][lo:hi].astype(int)-a
    ids=rig['ids'][a:b,0].astype(int)
    return points,tri,ids
def inspect(f):
    T=np.broadcast_to(np.eye(4),rest.shape).copy()
    T[:,:3,:3]=[np.array(Quaternion(q).to_matrix()) for q in z['q'][f]]
    T[0,:3,3]=z['loc'][f]
    T=rest@T@inv
    for i,j in enumerate(rig['parents']):
        if j>=0:T[i]=T[j]@T[i]
    pts=piano['verts'].copy()
    # Any inactive key is a forbidden surface. Keep the entire key triangle list.
    tri=piano['tris']
    m=piano['part'][tri[:,0]].astype(int)
    tri=tri[(m>=21)&(score[f,np.maximum(0,m-21)]<.018)]
    keys=tree(pts,tri)
    palms=[];pair=[];touch=[]
    for h,item in enumerate((150,159)):
        V,F,I=hand(item,T)
        palm=tree(V,F)
        palms.append(palm)
        hits=palm.overlap(keys)
        if hits:touch.append((h,len(hits),np.unique(piano['part'][tri[np.array(hits)[:,1],0]]).tolist()))
        # Choose only triangles whose dominant bones belong to one named finger.
        # Proximal web triangles bridge the bases and are intentionally excluded.
        group=(I-(27+16*h))//3
        groups=group[F]
        digits=[]
        for j in range(5):
            take=F[np.all(groups==j,axis=1)]
            v,t=np.unique(take.ravel(),return_inverse=True)
            digits.append(tree(V[v],t.reshape(-1,3)))
        for i in range(5):
            for j in range(i):
                hits=digits[i].overlap(digits[j])
                if hits:pair.append((h,j+1,i+1,len(hits)))
    return len(palms[0].overlap(palms[1])),pair,touch
frames=[160,162,164,166,168,170,174,205,252,256,261,271,294,318,353,375,381,383,388,
        1754,1756,1774,1796,1839,1862,1876,1877,1878,1879,1880,1881,1882,1884,1903,1914,
        1925,1927,1936,1943,1945,1968,1975,2008,2011,2013,2019,
        6948,6965,6982,7004,7040,7058,7068,7088,7109,7110,
        7611,7613,7614,7617,7630,7643,7649,7652,7653]
if 'Q2' in sys.argv or 'baseline' in sys.argv:frames=[*range(6875,6887),*range(7416,7435),*range(11033,11050)]
counts=np.zeros(3,int)
for f in frames:
    result=inspect(f)
    counts+=[int(bool(q)) for q in result]
    print(f,'left x right / intra-finger / inactive key',result,flush=True)
print('sampled frames',len(frames),'issues by category',counts.tolist(),flush=True)
