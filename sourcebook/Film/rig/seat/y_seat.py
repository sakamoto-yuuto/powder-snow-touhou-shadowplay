"""Blender companion for the alternate seated Y shape. Does not set any keyframes."""
from pathlib import Path
import numpy as np
import bpy
home=Path(__file__).resolve().parent
KEY='Piano • Seat'
def apply_shape(value=1.0,arm=None):
    """Apply seven relative shape keys in the original Y.Rig mesh coordinate frame."""
    arm=arm or bpy.data.objects['Y.Rig']
    with np.load(home/'Y_seat.npz') as f:
        names=f['mesh_names'].tolist()
        indices=f['vert_offsets']
        verts=f['verts']
        affected=f['seat_meshes'].tolist()
        children={o.name:o for o in arm.children}
        for name in affected:
            ob=children[name]
            i=names.index(name)
            v,w=indices[i:i+2]
            assert len(ob.data.vertices)==w-v
            if ob.data.shape_keys is None:ob.shape_key_add(name='Basis',from_mix=False)
            group=ob.data.shape_keys.key_blocks
            target=group.get(KEY) or ob.shape_key_add(name=KEY,from_mix=False)
            target.data.foreach_set('co',verts[v:w].reshape(-1))
            target.value=float(value)
            ob.data.update()
    return [children[n].data.shape_keys.key_blocks[KEY] for n in affected]
def apply_lower_body(arm=None):
    """Apply the six leg rotations and root offset. Leaves the upper body untouched."""
    arm=arm or bpy.data.objects['Y.Rig']
    with np.load(home/'Y_seat.npz') as f:
        for n,q in zip(f['bone_names'],f['seat_quat_wxyz']):
            if n in ('root','pelvis','skirt.01','skirt.02') or n.startswith(('thigh.','shin.','foot.')):
                b=arm.pose.bones[n]
                b.rotation_mode='QUATERNION'
                b.rotation_quaternion=q
                b.location=f['seat_root'] if n=='root' else (0,0,0)
    bpy.context.view_layer.update()
