from pathlib import Path
import bpy,numpy as np,sys
home=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(home.parents[1]/'Powder Snow.blend'),load_ui=False,use_scripts=False)
print('scene',bpy.context.scene.name,bpy.context.scene.unit_settings.scale_length,bpy.context.mode,bpy.context.active_object,bpy.context.selected_objects)
g=bpy.context.evaluated_depsgraph_get()
for r in 'YR':
    rt=next(o for o in bpy.context.scene.objects if o.type=='EMPTY' and o.name.startswith(r))
    print(rt.name,rt.matrix_world)
    data={}
    for o in sorted(rt.children_recursive,key=lambda x:(x.users_collection[0].name,x.name)):
        c=o.users_collection[0].name[:3]
        oo=o.evaluated_get(g)
        m=oo.to_mesh()
        p=np.empty((len(m.vertices),3),'f')
        m.vertices.foreach_get('co',p.ravel())
        mat=np.array(rt.matrix_world.inverted()@oo.matrix_world)
        p=(p@mat[:3,:3].T+mat[:3,3]).astype('f')
        print(c,o.name,o.type,len(p),'+'.join(f'{a.type}{getattr(a,"levels",None)}:{getattr(a,"render_levels",None)}' for a in o.modifiers),np.round(p.min(0),2),np.round(p.max(0),2))
        if c[2] not in ('1','3') or 'ear' in o.name.lower():data[o.name]=p
        oo.to_mesh_clear()
    np.savez(home/(r+'.meas.npz'),**data)
