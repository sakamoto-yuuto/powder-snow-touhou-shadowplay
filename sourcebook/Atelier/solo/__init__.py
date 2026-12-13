"""Two slow microphone lifts. Public calls: equip(role, objects, armature), perform(armature,t)."""
from pathlib import Path
from math import pi,sin,cos,radians
import bpy,json,numpy as np
from mathutils import Vector,Quaternion,Matrix
from fingers.pattern import frame
from orchestra import rotate as _apply
from . import microphone
from .kinematics import A,E,W,sample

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


def _smooth(a,b,t):
    x=max(0.,min(1.,(t-a)/(b-a)))
    return x*x*x*(10+x*(-15+6*x))


def rotate(rig,name,q):
    # Reflect FK rotations in the actor plane by conjugation, no negative scales.
    if rig['role']=='R':
        if name.endswith(('.L','.R')):
            name=name[:-1]+('R' if name[-1]=='L' else 'L')
        q=Quaternion((q.w,q.x,-q.y,-q.z))
    _apply(rig,name,q)


def _turn(rig,name,x,y,z):
    q=(Quaternion((0,0,1),radians(z))@Quaternion((0,1,0),radians(y))@
       Quaternion((1,0,0),radians(x)))
    rotate(rig,name,q)
    return q


def _bases():
    S,U,V=frame(1)
    f=Vector(W-E).normalized()
    u=(U-f*U.dot(f)).normalized()
    return Matrix((S,U,V)),Matrix((f,u,f.cross(u)))

_HAND,_FORE=_bases()

def angles(t):
    u=t if t<.5 else 1.-t
    lead=_smooth(.015,.392,u)
    assist=_smooth(.081,.399,u)
    upper=.32*lead+.68*assist
    breath=_smooth(.315,.44,u)*sin((t-.4)*pi*8)
    bias=_smooth(.31,.415,u)*sin((t-.41)*pi*5)
    return (18.-2.54*upper+.30*breath,
            8.+48.85*upper+.28*breath,
            23.-50.68*lead+.42*bias,
            18.+152.03*lead+.57*breath,
            18.-11.58*lead+.42*bias,
            .85*upper,
            -15.*upper+.48*bias),lead,upper,breath,bias


def perform(armature,t,*,refresh=True):
    """Write the FK rotation channels absolutely. t runs from 0 to 1, no frame changes."""
    if armature.get('role') not in ('Y','R'):raise ValueError('Unknown role')
    t=max(0.,min(1.,float(t)))
    params,lead,upper,breath,bias=angles(t)
    _turn(armature,'spine',.35*upper,-.30*lead,.62*upper)
    _turn(armature,'chest',-.55*upper+.22*breath,.17*lead,-.87*upper)
    _turn(armature,'neck',1.32*upper+.44*breath,.41*lead,1.17*upper)
    _turn(armature,'head',.95*upper+.26*breath,-.87*lead,1.1*lead-.5*bias)
    for name,x,y,z in [('clavicle.R',.51,.31,.31),('upper_arm.R',-3.8,-1.,-1.),
                       ('forearm.R',-4.7,.42,-2.),('hand.R',-.71,1.1,-1.25)]:
        _turn(armature,name,x*upper,y*lead,z*upper)
    clav=_turn(armature,'clavicle.L',-1.05*upper,-1.35*upper,-2.50*upper)
    _,_,_,_,_,up,fore,hand=sample(params)
    r1=Vector(E-A).rotation_difference(Vector(up[:,0]))
    r2=(Matrix(fore.tolist())@_FORE).to_quaternion().normalized()
    rh=(Matrix(hand.tolist())@_HAND).to_quaternion().normalized()
    rotate(armature,'upper_arm.L',clav.inverted()@r1)
    rotate(armature,'forearm.L',r1.inverted()@r2)
    rotate(armature,'hand.L',r2.inverted()@rh)
    if refresh:bpy.context.view_layer.update()
    return armature
