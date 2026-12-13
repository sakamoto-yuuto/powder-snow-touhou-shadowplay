import bpy,sys,numpy as np
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from tracks import SOURCES
sources={}
for name in 'YRGBTW':sources.setdefault(SOURCES[name][0],[]).append(name)
for path,names in sources.items():
    bpy.ops.wm.open_mainfile(filepath=str(root/path),load_ui=False,use_scripts=False)
    for k in names:
        obj=bpy.data.objects[k+'.Rig'];print(k,'parent',obj.parent and obj.parent.name,'direct',len(obj.children),'recursive',len(obj.children_recursive),'arm world',np.array(obj.matrix_world).round(2).tolist())
        print(' collections',[(c.name,len(c.all_objects)) for c in obj.users_collection])
        ch=[ch for ch in obj.children if ch.type=='MESH']
        print(' mesh parents',len(ch),sum(x.hide_viewport for x in ch),sum(x.hide_render for x in ch),ch[0].name,ch[-1].name,'data',list({item.type for x in ch for item in x.modifiers}))
        print(' active',len(bpy.data.actions),bpy.context.scene.unit_settings.scale_length,'root',np.array(obj.data.bones['root'].matrix_local).round(4).tolist(),'world',obj.parent and np.array(obj.parent.matrix_world).round(3).tolist())
        print(' vg order',list(obj.data.bones.keys())[:24])
    print('animatable',bpy.types.Object.bl_rna.properties['hide_viewport'].is_animatable)
print('RNA')
a=bpy.data.actions.new('Action 01')
s=a.slots.new('OBJECT','Player');l=a.layers.new('Performer');strip=l.strips.new(type='KEYFRAME')
b=strip.channelbags.new(s)
print('create',list(b.fcurves.bl_rna.functions['new'].parameters.keys()))
print('interp',[(i.identifier,i.value) for i in bpy.types.Keyframe.bl_rna.properties['interpolation'].enum_items])
print('groups',list(b.groups.bl_rna.functions['new'].parameters.keys()))
g=b.groups.new('World');f=b.fcurves.new(data_path='location',index=0);f.group=g
f.keyframe_points.add(3)
f.keyframe_points.foreach_set('co',np.array([0.,0.,10.,10.,20.,0.],'f4'))
f.keyframe_points.foreach_set('interpolation',np.array([0,1,0],'i4'));f.update()
print(f.evaluate(5),f.evaluate(15))
