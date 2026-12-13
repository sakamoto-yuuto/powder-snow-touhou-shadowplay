"""Test deformed triangulation against skirt, keys and pedal in Blender BVH.
Run with blender -b --factory-startup -t 2 --python-exit-code 1 -P bvh.py
"""
import numpy as np
from mathutils import Quaternion
from mathutils.bvhtree import BVHTree
from pathlib import Path
here=Path(__file__).resolve().parent
z=dict(np.load(here/'Q.npz'));r=dict(np.load(here/'../rig/seat/Y_seat.npz'));p=dict(np.load(here/'../artkeys/piano.npz'))
roll=np.load(here/'../artkeys/notes.npz')['press']
M=r['rest'].astype(float);Mi=np.linalg.inv(M)
def tree(v,tri):
 return BVHTree.FromPolygons(v.tolist(),tri.tolist(),all_triangles=True)
def transforms(F):
 B=np.broadcast_to(np.eye(4),M.shape).copy()
 B[:,:3,:3]=[np.array(Quaternion(q).to_matrix()) for q in z['q'][F]]
 B[0,:3,3]=z['loc'][F]
 T=M@B@Mi
 for i,j in enumerate(r['parents']):
  if j!=-1:T[i]=T[j]@T[i]
 return T
def get(T,index):
 a,b=r['vert_offsets'][index:index+2];c,d=r['tri_offsets'][index:index+2]
 v=r['verts'][a:b];tri=r['tris'][c:d].astype(int)-a
 out=np.zeros_like(v)
 for k in range(4):
  A=T[r['ids'][a:b,k]]
  out+=r['weights'][a:b,k,None]*(np.einsum('ijk,ik->ij',A[:,:3,:3],v)+A[:,:3,3])
 return out,tri
def legs(F):
 T=transforms(F)
 leg=tree(*get(T,170))
 L=tree(*get(T,163))
 print('leg',F,'cross left leg',len(leg.overlap(L)),'skirt',end=' ')
 for label in r['seat_meshes']:
  j=list(r['mesh_names']).index(label)
  v,t=get(T,j)
  cross=tree(v,t).overlap(leg)
  if cross:
   q=v[t[np.array(cross)[:,0]]].mean(1)
   print(j,len(cross),q.min(0).round(2),q.max(0).round(2),end=' ')
 print('pedal',end=' ')
 vid=z['pedal_vid']
 vp=p['verts'][vid]+z['pedal'][F]*z['pedal_displacement']
 tp=p['tris'][np.isin(p['tris'][:,0],vid)].astype(int)-vid[0]
 pad=tree(vp,tp)
 v,t=get(T,171);sole=tree(v,t)
 hits=sole.overlap(pad)
 dist=min(sole.find_nearest(pt)[3] for pt in vp[56:136])
 print(len(hits),'min gap',round(dist,4),'floor',round(min(v[:,2]),4),flush=True)
def hands(F):
 T=transforms(F)
 K=p['verts'].copy()
 for i,d in enumerate(roll[F]):
  if d==0:continue
  mask=p['part']==i+21; pivot=p['pivots'][i]
  K[mask]=(K[mask]-pivot)@np.array(Quaternion((1,0,0),d*p['angle']).to_matrix()).T+pivot
 tri=p['tris'][p['part'][p['tris'][:,0]]>=21];k=tree(K,tri)
 H=[]
 print('hands',F,end=' ')
 for j in (150,159):
  v,t=get(T,j);h=tree(v,t);H.append(h)
  hit=h.overlap(k)
  if hit:
   a,b=np.array(hit).T
   ks=p['part'][tri[b,0]]
   cur=roll[F][ks-21]
   print(j,len(hit),'unplayed',np.unique(ks[cur<.02]),end=' ')
 print('L vs R',len(H[0].overlap(H[1])),flush=True)
for f in [0,174,7662,14737,14750,14760,14775,14786,14820]:legs(f)
for f in [164,166,170,174,383,418,1157,1453,1578,1790,1810,1910,*range(2054,2073),2760,6507,6544,7040,7593,7613,7617,7685]:hands(f)
