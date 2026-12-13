"""Blender BVH contact checks from final serialized bone transforms."""
import numpy as np
from mathutils import Quaternion
from mathutils.bvhtree import BVHTree
from pathlib import Path
import sys
here=Path(__file__).resolve().parent
r=dict(np.load(here/'../rig/seat/Y_seat.npz'))
p=dict(np.load(here/'../props/mic.npz'))
k=dict(np.load(here/'../artkeys/piano.npz'))
z=dict(np.load(here/'Q.npz'))
fix=dict(np.load(here/'fixed.npz'))
M=r['rest'].astype(float);inv=np.linalg.inv(M)
def tree(v,tri):
 return BVHTree.FromPolygons(v.tolist(),tri.tolist(),all_triangles=True)
def fk(i):
 B=np.broadcast_to(np.eye(4),M.shape).copy()
 B[:,:3,:3]=[np.array(Quaternion(q).to_matrix()) for q in z['q'][i]]
 B[0,:3,3]=z['loc'][i]
 T=M@B@inv
 for a,b in enumerate(r['parents']):
  if b!=-1:T[a]=T[b]@T[a]
 return T
def mesh(T,i,j,step=1):
 a,b=r['vert_offsets'][j:j+2];c,d=r['tri_offsets'][j:j+2]
 v=r['verts'][a:b]-(1-z['seat'][i])*r['seat_delta'][a:b];tri=r['tris'][c:d].astype(int)-a
 out=np.zeros_like(v)
 for l in range(4):
  A=T[r['ids'][a:b,l]]
  out+=r['weights'][a:b,l,None]*(np.einsum('ijk,ik->ij',A[:,:3,:3],v)+A[:,:3,3])
 return out,tri
def plane(v,a,b,rad):
 D=b-a;u=np.clip((v-a)@D/(D@D),0,1)
 return float(np.min(np.linalg.norm(v-(a+D*u[:,None]),axis=1))-rad)
def boom(v):return plane(v,fix['base'],fix['clip'],.42)
def grip(i):
 T=fk(i);v,t=mesh(T,i,159)
 W=z['mic'][i];mv=p['verts']@W[:3,:3].T+W[:3,3]
 a,b=tree(v,t),tree(mv,p['tris']);pairs=a.overlap(b)
 idx=[]
 if pairs:
  ia,ib=np.array(pairs).T
  ids=r['ids'][slice(*r['vert_offsets'][159:161]),0]
  idx=list(map(int,np.unique(ids[t[ia,0]])))
 print('grip',round((i+int(z['start_frame']))/60,4),len(pairs),idx,'clearance hand/boom',round(boom(v),3),'mic/boom',round(boom(mv),3),flush=True)
def combined(T,i,lst):
 vs=[];ts=[];a=0
 for j in lst:
  v,t=mesh(T,i,j);vs.append(v);ts.append(t+a);a+=len(v)
 return np.vstack(vs),np.vstack(ts)
sel=k['part'][k['tris'][:,0]]
bench=tree(k['verts'],k['tris'][sel==1])
keys=tree(k['verts'],k['tris'][sel!=1])
def body(i):
 T=fk(i);mt=z['mic'][i];mv=p['verts']@mt[:3,:3].T+mt[:3,3];mic=tree(mv,p['tris'])
 lt,le=mesh(T,i,163);rt,re=mesh(T,i,170);A,B=tree(lt,le),tree(rt,re)
 bottom,bt=combined(T,i,[119,120,121,122,127,129,132])
 c=tree(bottom,bt)
 foot,ft=combined(T,i,[160,161,162,164,165,166,167,168,169,171,172,173]);f=tree(foot,ft)
 torso,tt=mesh(T,i,65);head,ht=mesh(T,i,0)
 print('body',round((i+int(z['start_frame']))/60,4),'foot_z',round(float(foot[:,2].min()),3),
   'seat vs L/R/feet/skirt',[len(x.overlap(bench)) for x in [A,B,f,c]],
   'keys skirt',len(c.overlap(keys)),'L/R vs skirt',len(A.overlap(c)),len(B.overlap(c)),
   'face/torso vs mic',len(tree(head,ht).overlap(mic)),len(tree(torso,tt).overlap(mic)),
   'torso_rod',round(boom(torso),2),flush=True)

for sec in np.arange(14940,15064)/60.:
 if sec==0: T=np.broadcast_to(np.eye(4),M.shape); i=-1
 else:
  i=round(sec*60)-int(z['start_frame']);T=fk(i)
 print(sec)
 a,b=mesh(T,i,163);l=tree(a,b)
 c,d=mesh(T,i,170);rt=tree(c,d)
 def box(v,t,pairs):
  if not pairs:return ''
  a=v[t[np.array(pairs)[:,0]]].mean(1)
  return str(a.min(0).round(1))+' to '+str(a.max(0).round(1))
 if sec>0:print('bench L',box(a,b,l.overlap(bench)))
 for j in [119,120,121,122,127,129,132]:
  v,t=mesh(T,i,j);g=tree(v,t)
  left=box(v,t,g.overlap(l));right=box(v,t,g.overlap(rt));p=box(v,t,g.overlap(keys)) if sec else ''
  if left or right or p:print(j,'L',left,'R',right,'K',p)
