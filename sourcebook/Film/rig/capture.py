"""Bake only the V18 evaluated displays to individual editable meshes."""
from pathlib import Path
import hashlib,sys
import bpy, numpy as np
from mathutils import Matrix
sys.dont_write_bytecode=True
home=Path(__file__).resolve().parent
sys.path.insert(0,str(home))
import bones
source=home.parents[1]/'Powder Snow.blend'
sha='CC2A585F97AC84BC4557F28712B89E37D1E26364B2541E7E65BD8AA6EFE1BF06'

def capture():
    assert hashlib.sha256(source.read_bytes()).hexdigest().upper()==sha
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
    bpy.context.preferences.filepaths.save_version=0
    scene=bpy.context.scene
    assert bpy.context.mode=='OBJECT' and abs(scene.unit_settings.scale_length-.01)<1e-7
    for r in 'YR':
        rt=next(o for o in scene.objects if o.type=='EMPTY' and o.name.startswith(r))
        children=sorted(rt.children_recursive,key=lambda o:(o.users_collection[0].name,o.name))
        assert all(o.parent==rt and o.type in ('MESH','CURVE') for o in children)
        rt.location=((1 if r=='R' else -1)*38.1,0,0)
        rt.scale=(1,)*3
        rt.rotation_euler=(0,)*3
        rt['study']='POWDER SNOW   /   V18   /   SKIN'
        bpy.context.view_layer.update()
        dg=bpy.context.evaluated_depsgraph_get()
        items=[]
        for o in children:
            eo=o.evaluated_get(dg)
            m=bpy.data.meshes.new_from_object(eo,preserve_all_data_layers=True,depsgraph=dg)
            assert len(m.vertices)>0 and len(m.materials)>0,o.name
            assert [x.material.name for x in o.material_slots]==[t.name for t in m.materials]
            m.transform(o.matrix_local)
            m.update()
            items.append((o,m))
        arm=bones.make_rig(r,rt.users_collection[0],rt)
        arm['source']='V18 | SHA256 '+sha
        geo=bones.arrays(r,arm)
        with np.load(home/f'{r}.rest.npz') as ref:
            for k in ref.files: assert np.array_equal(geo[k],ref[k]),k
        verts=[];tris=[];names=[];parts=[];vo=[0];to=[0]
        for o,m in items:
            name=o.name
            col=o.users_collection[0]
            part=int(col.name[2])
            p=np.empty((len(m.vertices),3),'f')
            m.vertices.foreach_get('co',p.ravel())
            m.calc_loop_triangles()
            f=np.empty((len(m.loop_triangles),3),'i')
            m.loop_triangles.foreach_get('vertices',f.ravel())
            verts.append(p)
            tris.append(f.astype('u4')+vo[-1])
            names.append(name)
            parts.append(part)
            vo.append(vo[-1]+len(p))
            to.append(to[-1]+len(f))
            if o.type=='MESH':
                o.modifiers.clear()
                o.data=m
            else:
                bpy.data.objects.remove(o,do_unlink=True)
                o=bpy.data.objects.new(name,m)
                col.objects.link(o)
                assert o.name==name
            m.name=name+' | V18'
            o.parent=arm
            o.matrix_parent_inverse=Matrix.Identity(4)
            o.matrix_basis=Matrix.Identity(4)
            assert len(o.vertex_groups)==0
        geo.update(verts=np.vstack(verts),tris=np.vstack(tris),mesh_names=np.array(names),
                   mesh_parts=np.array(parts,'u1'),vert_offsets=np.array(vo,'i4'),tri_offsets=np.array(to,'i4'))
        np.savez(home/f'{r}.base.npz',**geo)
        print('source:',r,len(names),'objects',vo[-1],'vertices',to[-1],'tris',geo['verts'].min(0),geo['verts'].max(0),flush=True)
    scene.name='POWDER SNOW   /   V18 • Rig'
    scene.render.filepath='//RigPreview.png'
    bpy.ops.wm.save_as_mainfile(filepath=str(home/'Base.blend'),compress=True)
if __name__=='__main__': capture()
