import bpy,bmesh,sys,time
from pathlib import Path
p=Path(__file__).resolve()
start=time.perf_counter()
bpy.ops.wm.open_mainfile(filepath=str(p.parents[2]/'Powder Snow.blend'),load_ui=False)
s=bpy.context.scene
print('open',time.perf_counter()-start,flush=True)
for o in s.objects:
 if not 'clavicles' in o.name:continue
 me=o.data
 print(o.name,[(len(f.vertices),f.center.z) for f in me.polygons if len(f.vertices)>4],o.modifiers[0].quality,flush=True)
 if 'flat' in sys.argv:o.modifiers[0].use_limit_surface=False
 else:
  bm=bmesh.new();bm.from_mesh(me)
  for f in list(bm.faces):
   v=list(f.verts);n=len(v)
   if n<=4 or ('neck' in sys.argv and n<200):continue
   mi=f.material_index;bm.faces.remove(f)
   for j in range(n//2):
    q=bm.faces.new(list(dict.fromkeys(v[i] for i in [j,j+1,-j-1,-j])))
    q.smooth=True;q.material_index=mi
  print('nonmanifold',sum(not e.is_manifold for e in bm.edges),flush=True)
  bm.to_mesh(me);bm.free();me.update()
dg=bpy.context.evaluated_depsgraph_get()
for o in s.objects:
 if o.type not in ['MESH','CURVE']:continue
 t=time.perf_counter();ev=o.evaluated_get(dg);m=ev.to_mesh();d=time.perf_counter()-t
 if d>.03 or 'clavicles' in o.name:print('to_mesh',o.name,d,flush=True)
 ev.to_mesh_clear()
print('all',time.perf_counter()-start,flush=True)
s.cycles.device='CPU';s.render.resolution_x=s.render.resolution_y=32;s.render.resolution_percentage=100;s.cycles.samples=1;s.cycles.use_denoising=False;s.render.use_persistent_data=True
for i in range(2):
 t=time.perf_counter();bpy.ops.render.render();print('render',i,time.perf_counter()-t,flush=True)
