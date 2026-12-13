"""Derive pre-skin correctives from a DQ target in the isolated Grip.blend scene."""
import bpy
import math
import numpy as np
import os
from pathlib import Path

base = Path(__file__).resolve().parent
if not bpy.app.background or bpy.data.filepath:
    raise RuntimeError('Use -b --factory-startup')
print('correct PID',os.getpid(),bpy.app.version_string,flush=True)
bpy.ops.wm.open_mainfile(filepath=str(base/'Grip.blend'),load_ui=True,use_scripts=False)
bpy.context.preferences.filepaths.save_version=0
scene=bpy.context.scene
scene.frame_set(30)
rig=scene.objects['Flex']
obs=[o for o in scene.objects if o.type=='MESH' and o.modifiers.get('Skin')]
assert len(obs)==4


def xyz(mesh):
    co=np.empty(len(mesh.vertices)*3,np.float32)
    mesh.vertices.foreach_get('co',co)
    return co.reshape(-1,3).astype(np.float64)


def capture():
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    return {o.name:xyz(o.evaluated_get(dg).data) for o in obs}


desired=capture()
for o in obs:
    o.modifiers['Skin'].use_deform_preserve_volume=False
linear=capture()
for o in obs:
    # Both objects have identity world transforms. Each blend strip has one hinge.
    rest=xyz(o.data)
    w=np.zeros((len(rest),len(o.vertex_groups)))
    for p in o.data.vertices:
        for g in p.groups:
            w[p.index,g.group]=g.weight
    assert np.max(abs(w.sum(1)-1))<1.e-6 and w.shape[1]==3
    assert not np.any((w[:,0]>0)&(w[:,2]>0))
    bones=[rig.pose.bones[g.name] for g in o.vertex_groups]
    skin=np.array([np.array(b.matrix)@np.linalg.inv(np.array(b.bone.matrix_local)) for b in bones])
    A=(w@skin[:,:3,:3].reshape(3,9)).reshape(-1,3,3)
    if np.linalg.cond(A).max()>5:
        raise ValueError('Near-singular skinning blend. Change weights or split the twist.')
    delta=np.linalg.solve(A,(desired[o.name]-linear[o.name])[:,:,None])[:,:,0]
    o.shape_key_add(name='Basis',from_mix=False)
    for i,label in [(1,'PIP'),(2,'DIP')]:
        active=(w[:,i-1]>0)&(w[:,i]>0)
        key=o.shape_key_add(name=label+' / round',from_mix=False)
        coords=rest.copy()
        coords[active]+=delta[active]
        key.data.foreach_set('co',coords.astype(np.float32).ravel())
        fc=key.driver_add('value')
        driver=fc.driver
        driver.type='SCRIPTED'
        var=driver.variables.new()
        var.type='TRANSFORMS'
        var.name='bend'
        target=var.targets[0]
        target.id=rig
        target.bone_target=bones[i].name
        target.transform_type='ROT_X'
        target.transform_space='LOCAL_SPACE'
        target.rotation_mode='SWING_TWIST_X'
        angle=2*math.atan2(bones[i].rotation_quaternion.x,bones[i].rotation_quaternion.w)
        assert 0<angle<math.pi
        t=f'min(1,max(0,bend/{angle:.12g}))'
        driver.expression=f'{t}*{t}'
        assert driver.is_simple_expression
        print(o.name,label,active.sum(),'rest mm',round(float(np.linalg.norm(delta[active],axis=1).max()*10),5),
              driver.expression,flush=True)
scene.frame_set(45)
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(base/'Corrected.blend'),compress=True)
