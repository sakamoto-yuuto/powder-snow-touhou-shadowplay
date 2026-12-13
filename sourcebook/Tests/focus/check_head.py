from pathlib import Path
import sys,math,zipfile,bpy,bmesh,numpy as np
from mathutils.bvhtree import BVHTree
home=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(home/'src'))
from face import Portrait
if 'delivery' in sys.argv:
 bpy.ops.wm.open_mainfile(filepath=str(home/'Powder Snow.blend'),load_ui=False)
else:
 bpy.ops.wm.read_factory_settings(use_empty=True)
 for r in 'YR':Portrait(r).go()
source=zipfile.ZipFile(home/'Tests/focus/before/v5.zip').read('face.py')
old={}
exec(compile(source,'v5.py','exec'),old)
for role in 'YR':
 x=old['Portrait'](role)
 y=Portrait(role)
 for z in (141.8,142.68,144.0,147.8):
  w0=x.ring(z)[0];w1=y.ring(z)[0]
  print('face width',role,z,round(w0*2,3),round(w1*2,3),'change',round(100*(w1/w0-1),1),'%',flush=True)
issues=[];n=0
for obj in list(bpy.context.scene.objects):
 if obj.type!='MESH':continue
 if not any(u in obj.name for u in ['Face · orbital cavities','Sclera · globe']):continue
 n+=1
 bm=bmesh.new();bm.from_mesh(obj.data);bm.normal_update()
 bm.faces.ensure_lookup_table()
 bvh=BVHTree.FromBMesh(bm)
 bad=[(i,j) for i,j in bvh.overlap(bvh) if i<j and not set(bm.faces[i].verts[:])&set(bm.faces[j].verts[:])]
 non=sum(not e.is_manifold for e in bm.edges)
 folded=sum(not e.is_contiguous for e in bm.edges)
 volume=bm.calc_volume(signed=True)
 print(obj.name,'vol',volume,'self intersections',len(bad),'non-manifold',non,'inconsistent',folded,'flat',sum(f.calc_area()<1e-10 for f in bm.faces),flush=True)
 if non or folded or bad or volume<0:
  print('collisions:',[(i,j,tuple(round(a,3) for a in bm.faces[i].calc_center_median())) for i,j in bad[::max(1,len(bad)//12)][:12]])
  issues.append(obj.name)
 bm.free()
assert n==6 and not issues,(n,issues)
print("PASS face + eye topology",flush=True)
