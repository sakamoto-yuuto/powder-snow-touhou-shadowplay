"""Attach a static, editable hand grip to an existing wrist."""
from pathlib import Path
import bpy, json
from . import microphone

def equip(role,objects,armature):
    """Call after orchestra.attach. Returns the microphone handle and all of its parts."""
    if role not in ('Y','R') or armature.get('role')!=role:
        raise ValueError('Actor and body rig must match.')
    side=1 if role=='Y' else -1
    ex='.L' if side==1 else '.R'
    root=next(o for o in objects if o.type=='ARMATURE' and o.get('hand_side')==side and o.parent==armature)
    if root.parent_type!='BONE' or root.parent_bone!='hand'+ex:
        raise ValueError('Bind the hand to hand'+ex+' first.')
    grip=json.loads(Path(__file__).with_name('grip.json').read_text(encoding='utf8'))
    for name,q in grip['rotation_wxyz'].items():
        b=root.pose.bones[name[:-2]+ex]
        b.rotation_mode='QUATERNION'
        b.rotation_quaternion=q if side==1 else (q[0],q[1],-q[2],-q[3])
    current=next((o for o in root.children if o.get('section')=='solo'),None)
    added=[current,*current.children] if current else microphone.build(root,grip['grip_cm'])
    armature['solo']='Vocal / '+role
    bpy.context.view_layer.update()
    return added
