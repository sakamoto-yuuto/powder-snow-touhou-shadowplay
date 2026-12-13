import bpy,bmesh,numpy as np
from mathutils.bvhtree import BVHTree
from pathlib import Path
bpy.ops.wm.open_mainfile(filepath=str(Path(__file__).resolve().parents[2]/'Powder Snow.blend'),load_ui=False)
s=bpy.context.scene
def tree(o):
 dg=bpy.context.evaluated_depsgraph_get()
 ev=o.evaluated_get(dg);me=ev.to_mesh()
 pts=np.empty(len(me.vertices)*3,dtype='f')
 me.vertices.foreach_get('co',pts)
 bm=bmesh.new();bm.from_mesh(me)
 tree=BVHTree.FromBMesh(bm)
 ev.to_mesh_clear();bm.free()
 return pts.reshape(-1,3),tree
def compare(coords,T,caption):
 d=np.array([T.find_nearest(co)[3] for co in coords])
 x,y,z=coords.T
 visible=(z>80)&(z<141)&((abs(x)>18)|(z>116))
 wrist=(z<81)
 for what,which in (('all',z>0),('exposed',visible),('wrist',wrist)):
  print(caption,what,'cm at 50%,95%,99%,100%',np.percentile(d[which],[50,95,99,100]),'at',coords[which][d[which].argmax()],flush=True)
for o in s.objects:
 if 'clavicles' not in o.name:continue
 old,tr=tree(o)
 o.modifiers[0].use_limit_surface=False
 flat,tf=tree(o)
 o.modifiers[0].use_limit_surface=True
 me=o.data;bm=bmesh.new();bm.from_mesh(me)
 for f in list(bm.faces):
  v=list(f.verts);n=len(v)
  if n<=4:continue
  mi=f.material_index;bm.faces.remove(f)
  for j in range(n//2):
   q=bm.faces.new(list(dict.fromkeys(v[i] for i in [j,j+1,-j-1,-j])))
   q.smooth=True;q.material_index=mi
 bm.to_mesh(me);bm.free();me.update()
 caps,tc=tree(o)
 for a,b,label in [(old,tf,'old2flat'),(flat,tr,'flat2old'),(old,tc,'old2caps'),(caps,tr,'caps2old')]:
  compare(a,b,o.name[0]+label)
