"""Read Rig.blend, apply the exported local rotations without keying and inspect the evaluated mesh."""
from pathlib import Path
import sys,bpy,json
from mathutils import Matrix,Vector
home=Path(__file__).resolve().parent
sys.path.insert(0,str(home));sys.dont_write_bytecode=True
from replay import *
def scene(tag):
    bpy.ops.wm.open_mainfile(filepath=str(home.parent/'rig'/'Rig.blend'),load_ui=False,use_scripts=False)
    D,Q,V,S,M,C,W=load(tag)
    arm=bpy.data.objects[tag+'.Rig']
    arm.parent.location=(0,0,0)
    other=bpy.data.objects[('R' if tag=='Y' else 'Y')+'.Rig']
    for obj in other.children_recursive:obj.hide_render=True
    for n,q in zip(D['bone_names'],Q['q']):
        bone=arm.pose.bones[n];bone.rotation_mode='QUATERNION';bone.rotation_quaternion=q.tolist()
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    err=0.
    for n,a,b in zip(D['mesh_names'],D['vert_offsets'],D['vert_offsets'][1:]):
        e=bpy.data.objects[n].evaluated_get(dg)
        p=np.empty((b-a,3),'f4');e.data.vertices.foreach_get('co',p.ravel())
        err=max(err,float(np.max(np.linalg.norm(p-V[a:b],axis=1))))
    pose=arm.pose.bones['hand.R']
    cm=np.array(pose.matrix@pose.bone.matrix_local.inverted())@Q['mic']
    dist=np.linalg.norm(transform(cm,M['verts'])-W,axis=1).max()
    print(tag,'Blender vs standalone LBS',err,'mic',dist,'actions',len(bpy.data.actions),flush=True)
    assert err<.00025 and dist<.00025 and len(bpy.data.actions)==0
    me=bpy.data.meshes.new('Handheld')
    me.from_pydata(M['verts'].tolist(),[],M['tris'].tolist())
    o=bpy.data.objects.new('Microphone',me)
    sc=bpy.context.scene;sc.collection.objects.link(o)
    o.matrix_world=Matrix(cm)
    vals,ids=np.unique(M['value'][M['tris'][:,0]],return_inverse=True)
    for k in vals:
        mat=bpy.data.materials.new('Oxide')
        mat.use_nodes=True;bs=mat.node_tree.nodes.get('Principled BSDF')
        bs.inputs['Base Color'].default_value=(.012+.23*k**2,.016+.27*k**2,.021+.33*k**2,1.)
        bs.inputs['Metallic'].default_value=.33
        bs.inputs['Roughness'].default_value=.38
        me.materials.append(mat)
    me.polygons.foreach_set('material_index',ids.astype('i4'));me.update()
    sc.render.engine='CYCLES';sc.cycles.device='CPU'
    sc.cycles.denoising_use_gpu=False;sc.cycles.use_denoising=True
    sc.cycles.samples=3;sc.cycles.max_bounces=2
    sc.render.resolution_percentage=100
    sc.render.use_persistent_data=True;sc.render.image_settings.file_format='PNG'
    cam=sc.camera;cam.data.type='ORTHO';cam.data.clip_end=1400
    for label,at,angle,ele,span,w,h in [
            ('sing',(-1,-6,133),-20,3,67.,654,763),
            ('grip',Q['grip']+[0,1.75,1.04],-57,6,26.,656,692),
            ('thumb',Q['grip']+[0,1.6,1.8],49,7,25.,656,636),
            ('side',(0,-6,133),-88,0,68.,655,747)]:
        if 'all' not in sys.argv and label not in sys.argv:continue
        sc.render.resolution_x=w;sc.render.resolution_y=h
        cam.data.ortho_scale=span
        a,b=np.deg2rad([angle,ele])
        target=Vector(at)
        cam.location=target+Vector((np.sin(a)*np.cos(b),-np.cos(a)*np.cos(b),np.sin(b)))*420
        cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
        sc.render.filepath=str(home/f'{tag}-{label}.png')
        bpy.ops.render.render(write_still=True)
    return [err,float(dist)]
if __name__=='__main__':
    result={tag:scene(tag) for tag in 'YR'}
    (home/'readback.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
