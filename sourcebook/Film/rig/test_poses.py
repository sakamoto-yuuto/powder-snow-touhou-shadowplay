"""One-joint deformation probes. No actions, keyframes, or saved poses."""
from math import radians
from mathutils import Quaternion
probes={
    'shoulder':('upper_arm.L',(0,0,1),-74),
    'elbow':('forearm.L',(1,0,0),-76),
    'wrist':('hand.L',(1,0,0),28),
    'finger':('index.01.L',(1,0,0),24),
    'neck':('neck',(0,1,0),24),
    'knee':('shin.L',(1,0,0),34),
    'ankle':('foot.L',(1,0,0),-16),
    'hem':('skirt.01',(1,0,0),7),
    'hair':('hair.01',(1,0,0),6)
}
def exercise(arm,which):
    for pb in arm.pose.bones:
        pb.rotation_mode='QUATERNION'
        pb.rotation_quaternion=(1,0,0,0)
        pb.location=(0,0,0)
    if which!='still':
        name,axis,angle=probes[which]
        arm.pose.bones[name].rotation_quaternion=Quaternion(axis,radians(angle))
