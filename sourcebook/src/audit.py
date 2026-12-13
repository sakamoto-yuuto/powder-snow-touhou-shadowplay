from pathlib import Path
import bpy,sys,math,json,bmesh,numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
home=Path(__file__).resolve().parents[1]
path=home/'Powder Snow.blend'
bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
sc=bpy.context.scene
assert len([o for o in sc.objects if o.type=='EMPTY'])==2
assert all('02 shoulders   03 coiffure' in o['collection_guide'] for o in sc.objects if o.type=='EMPTY')
assert not bpy.data.libraries
assert all(im.packed_file or im.source!='FILE' or not im.filepath for im in bpy.data.images)
assert sc.camera and sc.camera.data.type=='ORTHO'
assert sc.camera.data.ortho_scale==182
dg=bpy.context.evaluated_depsgraph_get()
out={}
for ro in ['Y','R']:
 info={}
 tree={k:[] for k in 'hands dress'.split()}
 bounds=[]
 for j,part in enumerate(['face','body','hair','dress','hands','legs']):
  col=next(c for c in bpy.data.collections if c.name.startswith(f'{ro}.{j+1}  '))
  assert col.objects[:]
  count=tri=0;lim=[]
  for o in col.objects:
   assert o.type in ['CURVE','MESH'] and o.parent and not o.hide_render and o.data.materials[:],o.name
   ev=o.evaluated_get(dg);me=ev.to_mesh()
   assert len(me.vertices) and len(me.polygons)>0,o.name
   count+=len(me.vertices);tri+=len(me.loops)-2*len(me.polygons)
   xyz=np.empty(len(me.vertices)*3,dtype='f');me.vertices.foreach_get('co',xyz)
   assert np.isfinite(xyz).all()
   m=np.array(ev.matrix_world);coords=xyz.reshape(-1,3)@m[:3,:3].T+m[:3,3]
   lim.extend([coords.min(axis=0),coords.max(axis=0)])
   if part in tree:
    bm=bmesh.new();bm.from_mesh(me);bm.transform(ev.matrix_world)
    tree[part].append((o.name,BVHTree.FromBMesh(bm)))
    bm.free()
   ev.to_mesh_clear()
  bounds+=lim
  info[part]=[len(col.objects),count,tri]
 hits=[(n,m1) for n,a in tree['hands'] for m1,b in tree['dress'] if a.overlap(b)]
 lo=np.min(bounds,axis=0);hi=np.max(bounds,axis=0)
 info['min_xyz']=lo.round(3).tolist();info['max_xyz']=hi.round(3).tolist()
 info['hand_dress_intersection']=hits
 print(ro,info,flush=True)
 assert abs(lo[2])<.12 and 160<hi[2]<174
 assert (hi[0]<0 if ro=='Y' else lo[0]>0)
 assert not hits
 out[ro]=info
(home/'Tests/root/audit.json').write_text(json.dumps(out,indent=2,ensure_ascii=False),'utf-8')
print('PASS: reopen, parts, anchors, foot height, dress/hand BVH, textures',flush=True)
