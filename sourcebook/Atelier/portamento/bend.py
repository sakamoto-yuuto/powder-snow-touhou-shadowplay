"""Standalone articulation proof, not installed on the finished actor."""
import sys,json
from pathlib import Path
from math import radians
sys.dont_write_bytecode=True
import bpy
from mathutils import Vector,Quaternion
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(here.parent)]
from portamento import _upper
from atlas import blend
from proof import check,clay,render,role,tag

s=bpy.context.scene
for o in s.objects:
    o.hide_render=True
yoke=_upper(role)
arm=bpy.data.armatures.new('Test')
rig=bpy.data.objects.new('Test',arm)
s.collection.objects.link(rig)
bpy.context.view_layer.objects.active=rig
bpy.ops.object.mode_set(mode='EDIT')
def bone(name,start,end,parent=None):
    b=arm.edit_bones.new(name)
    b.head=start
    b.tail=end
    if parent is not None:
        b.parent=arm.edit_bones[parent]

bone('Chest',(0,0,100),(0,0,128))
for side in (1,-1):
    suffix = '.L' if side>0 else '.R'
    shoulder=(side*12.37,.05,124.18)
    elbow=(side*19.06,1.39,103.05)
    wrist=(side*26.16,-1.51,84.47)
    bone('Arm'+suffix,shoulder,elbow,'Chest')
    bone('Forearm'+suffix,elbow,wrist,'Arm'+suffix)
bpy.ops.object.mode_set(mode='OBJECT')
groups={b.name:yoke.vertex_groups.new(name=b.name) for b in arm.bones}
for v in yoke.data.vertices:
    x,y,z=v.co
    suffix='.L' if x>=0 else '.R'
    x=abs(x)
    # A wide deltoid transition, excluding vertices on the pads of the trunk.
    w=blend((x-8.87-1.03*blend((122.-z)/5.)-.83*blend((z-126.)/3.))/4.89)
    w*=blend((6.6-abs(y))/2.4)
    depth=(z-103.05)-.347*(x-19.06)+.05*(y-1.39)
    e=blend((4.83-depth)/9.66)
    for group,weight in [('Chest',1.-w),('Arm'+suffix,w*(1.-e)),('Forearm'+suffix,w*e)]:
        if weight>0:
            groups[group].add([v.index],weight,'REPLACE')
mod=yoke.modifiers.new('Test','ARMATURE')
mod.object=rig
mod.use_deform_preserve_volume=True
yoke.modifiers.move(1,0)
def rotate(name,q):
    b=rig.pose.bones[name]
    r=b.bone.matrix_local.to_quaternion()
    b.rotation_mode='QUATERNION'
    b.rotation_quaternion=r.inverted() @ q @ r
data=[]
for lift,front,elbow_angle in [(0,0,0),(24,0,10),(12,27,46),(10,36,69)]:
    for side in (1,-1):
        suf='.L' if side>0 else '.R'
        rotate('Arm'+suf,Quaternion((0,1,0),radians(-lift*side)) @
               Quaternion((1,0,0),radians(-front)))
        rotate('Forearm'+suf,Quaternion((1,0,0),radians(-elbow_angle)))
    bpy.context.view_layer.update()
    result=check(yoke,True)
    result['degrees']=[lift,front,elbow_angle]
    data.append(result)
    result['whole_yoke_volume_ratio']=result['volume']/data[0]['volume']
    print(result,flush=True)
(here/f'{tag}-{role}-bend.json').write_text(json.dumps(data,indent=1),encoding='utf8')
if 'render' in sys.argv:
    assert role=='R'
    from minuet import build
    build(role)
    clay(s)
    # No hand or wrist sub-rig is part of this test.
    render(s,[o for o in s.objects if not o.hide_render and o.type=='MESH'],'bend')
assert not any(x['self_overlaps'] or x['bad_edges'] or x['nonmanifold'] for x in data)
