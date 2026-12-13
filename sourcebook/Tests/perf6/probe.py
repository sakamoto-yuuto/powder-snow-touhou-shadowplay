import time,bpy,os,collections
from pathlib import Path
start=time.perf_counter()
def log(*a): print(round(time.perf_counter()-start,4),*a,flush=True)
log('opening')
bpy.ops.wm.open_mainfile(filepath=str(Path(__file__).resolve().parents[2]/'Powder Snow.blend'), load_ui=False)
log('open')
s=bpy.context.scene
log(bpy.context.mode,s.unit_settings.length_unit,len(bpy.context.selected_objects),len(bpy.data.collections),collections.Counter(o.type for o in s.objects))
dg=bpy.context.evaluated_depsgraph_get()
log('depgraph')
for i in range(2):
 for o in s.objects:
  if o.type not in ['CURVE','MESH']: continue
  t=time.perf_counter();ev=o.evaluated_get(dg);me=ev.to_mesh()
  d=time.perf_counter()-t
  if d>.002:log('slow to_mesh',round(d,5),o.name,len(me.vertices))
  ev.to_mesh_clear()
 log('pass',i)
for o in s.objects:
 for mod in o.modifiers:log(o.name,mod.type,mod.execution_time,len(o.data.vertices),max(len(p.vertices) for p in o.data.polygons))
s.cycles.device='CPU';s.render.resolution_x=s.render.resolution_y=32;s.render.resolution_percentage=100;s.cycles.samples=1;s.cycles.use_denoising=False;s.render.use_persistent_data=True
for i in range(2):
 log('render begin',i)
 bpy.ops.render.render()
 log('render end',i)
