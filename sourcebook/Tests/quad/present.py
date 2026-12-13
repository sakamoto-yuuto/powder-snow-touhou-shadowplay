"""Package the accepted sample for inspection; never save or mutate the actual portraits."""
from pathlib import Path
import bpy,bmesh,json,math,datetime
from mathutils import Quaternion,Vector
root=Path(__file__).resolve().parent
qa=root/'retopo_work'/'qa'/'it05'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
def note(s):
 print(s,flush=True)
 with (root.parents[1]/'HANDOFF.md').open('a',encoding='utf8') as f:f.write(datetime.datetime.now().astimezone().isoformat()+' Tests/quad/present.py '+s+'\n')
def collection(s):
 c=bpy.data.collections.new(s);sc.collection.children.link(c);return c
def caption(label,x,z,size):
 d=bpy.data.curves.new(label,'FONT');d.body=label;d.align_x='CENTER';d.align_y='CENTER';d.size=size;d.space_character=1.1
 o=bpy.data.objects.new(label,d);labels.objects.link(o);o.location=(x,0,z);o.rotation_euler[0]=math.pi/2;o.color=(.42,.53,.63,1);o.hide_select=True
panels=collection('01   /   Eye studies   •   睑缘对照')
heads=collection('02   /   Marked heads   •   头雕选环')
labels=collection('03   /   Labels')
with bpy.data.libraries.load(str(qa/'Study.blend'),link=False) as (src,obj):
 obj.objects=[who+'_'+key for who in ['Yuki','Rina'] for key in ['Original','Fair','Head']]
tests=[]
for o in obj.objects:
 assert o
 who,key=o.name.split('_')
 coll=heads if key=='Head' else panels
 coll.objects.link(o)
 o.hide_viewport=False;o.hide_set(False);o.hide_render=False
 o.show_wire=key!='Head';o.show_all_edges=True
 o.color=(.62,.49,.55,1) if who=='Yuki' else (.41,.54,.75,1)
 bpy.context.view_layer.update()
 o.select_set(True);bpy.context.view_layer.objects.active=o
 bpy.ops.object.mode_set(mode='EDIT')
 bpy.ops.mesh.select_mode(type='EDGE')
 bm=bmesh.from_edit_mesh(o.data)
 bm.verts.ensure_lookup_table()
 layer=bm.verts.layers.deform.active
 for g in o.vertex_groups:
  if not g.name.startswith('LOOP_'):continue
  ids=[v.index for v in bm.verts if v[layer].get(g.index,0)>.5]
  count=252 if key!='Fair' else 150
  assert len(ids)==count
  expected={tuple(sorted((u,v))) for u,v in zip(ids,ids[1:]+ids[:1])}
  for k in [2,count//4,count//2,3*count//4]:
   bpy.ops.mesh.select_all(action='DESELECT')
   e=bm.edges.get((bm.verts[ids[k]],bm.verts[ids[k+1]]))
   assert e is not None
   e.select_set(True)
   bmesh.update_edit_mesh(o.data,destructive=False)
   bpy.ops.mesh.select_edge_loop_multi()
   actual={tuple(sorted(v.index for v in e.verts)) for e in bm.edges if e.select}
   assert actual==expected,(o.name,g.name,k,len(actual),len(actual-expected))
   tests.append([o.name,g.name,k,len(actual)])
 bpy.ops.mesh.select_all(action='DESELECT')
 bpy.ops.object.mode_set(mode='OBJECT')
 o.select_set(False)
 if key=='Head':
  o.location=(-11 if who=='Yuki' else 11,0,-150)
 else:
  for f in o.data.polygons:f.use_smooth=True
  x=-3.43 if key=='Original' else 3.43;z=2.58 if who=='Yuki' else -2.58
  o.location=(x,0,z)
  caption(who.upper()+'     /     '+('ORIGINAL     /     3024' if x<0 else 'RETOPO     /     1800'),x,z+2.40,.248)
 note(o.name+' native loop verification '+str(len(tests)))
(qa/'native.json').write_text(json.dumps(tests,indent=1),encoding='utf-8')
assert len(tests)==96
heads.hide_viewport=True;heads.hide_render=True
for screen in bpy.data.screens:
 for area in screen.areas:
  if area.type!='VIEW_3D':continue
  sp=area.spaces.active
  sp.region_3d.view_rotation=Quaternion((1,0,0),math.pi/2)
  sp.region_3d.view_perspective='ORTHO'
  sp.region_3d.view_location=(0,0,.2)
  sp.region_3d.view_distance=12.8
  sp.overlay.show_floor=False;sp.overlay.show_ortho_grid=False;sp.overlay.show_cursor=False
  sp.overlay.show_axis_x=False;sp.overlay.show_axis_y=False;sp.overlay.show_axis_z=False
  sp.overlay.show_relationship_lines=False
  sp.shading.type='SOLID';sp.shading.color_type='OBJECT';sp.shading.show_cavity=True
bpy.context.view_layer.objects.active=None
sc['readme']='Left original · Right retopology. Only sample strips of the anatomical left eyes. Enable collection 02 for read-only study copies with 6 named loops per head.'
sc.unit_settings.system='METRIC';sc.unit_settings.scale_length=.01
bpy.context.preferences.filepaths.save_version=0
out=root/'Eye Loops.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
bpy.ops.wm.open_mainfile(filepath=str(out),load_ui=False)
assert len([o for o in bpy.context.scene.objects if o.type=='MESH' and o.visible_get()])==4
note('PASS 96 native edge selections, packaged 4 visible controls, 2 hidden heads. '+str(out))
