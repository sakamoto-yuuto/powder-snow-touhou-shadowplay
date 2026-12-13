"""Check a very small patch of the two digits using Blender BVH."""
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
root=Path(__file__).resolve().parent
rig=dict(np.load(root/'../../rig/seat/Y_seat.npz'))
data=dict(np.load(root/'webtemp.npz'))
a,b=rig['vert_offsets'][150:152];l,r=rig['tri_offsets'][150:152]
src=rig['tris'][l:r].astype('i');I=rig['ids'][:,0].astype('i')
group=(I[src]-27)//3
def patch(j):
    t=src[np.all(group==j,axis=1)]
    v,t=np.unique(t.ravel(),return_inverse=True)
    ids=rig['ids'][v].astype('i')
    w=rig['weights'][v]
    x=np.column_stack([rig['verts'][v],np.ones(len(v),'f')])
    triangles=t.reshape(-1,3).tolist()
    def tree(M):
        coords=np.einsum('ik,ikjl,il->ij',w,M[ids,:,:],x)[:,:3]
        return BVHTree.FromPolygons(coords.tolist(),triangles,all_triangles=True)
    return tree
A=patch(3);B=patch(4)
scores=[]
for i in np.argsort(data['options'][:,0]):
    M=data['poses'][i];score=len(A(M).overlap(B(M)))
    scores.append([score,*data['options'][i]])
    if sum(x[0]==0 for x in scores)>=8:break
print('checked',len(scores))
print(np.array(sorted(scores)[:10]).round(4))
