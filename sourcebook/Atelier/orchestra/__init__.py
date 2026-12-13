"""Editable FK body for one Atelier actor. Rest coordinates are centimetres, +X is .L."""
import bpy
from math import pi, sin, cos, radians
from mathutils import Matrix, Vector, Quaternion
from atlas import blend


def _skeleton(role,collection):
    data=bpy.data.armatures.new(role+'.Orchestra')
    rig=bpy.data.objects.new(role+'.Orchestra',data)
    collection.objects.link(rig)
    rig['role']=role
    rig['atelier_body']=True
    rig['units']='cm'
    data.display_type='STICK'
    rig.show_in_front=True
    previous=bpy.context.view_layer.objects.active
    selected=list(bpy.context.selected_objects)
    for ob in selected:
        ob.select_set(False)
    bpy.context.view_layer.objects.active=rig
    rig.select_set(True)
    groups={}
    def add(name,head,tail,parent=None,group='Spine',guide=(0,-1,0)):
        b=data.edit_bones.new(name)
        b.head=head
        b.tail=tail
        if parent:
            b.parent=data.edit_bones[parent]
            b.use_connect=(b.head-b.parent.tail).length<1e-5
        if guide:
            b.align_roll(Vector(guide))
        b.use_deform=name!='root'
        groups[name]=group
    bpy.ops.object.mode_set(mode='EDIT')
    try:
        add('root',(0,0,0),(0,0,7.5),group='Placement')
        add('pelvis',(0,.65,85.45),(0,.50,97.6),'root')
        add('spine',(0,.50,97.6),(0,.19,110.9),'pelvis')
        add('chest',(0,.19,110.9),(0,.54,130.2),'spine')
        add('neck',(0,.54,130.2),(0,-.50,140.6),'chest')
        add('head',(0,-.50,140.6),(0,.18,160.2),'neck')
        for side,s in ((1,'.L'),(-1,'.R')):
            shoulder=(12.37*side,.05,124.18)
            elbow=(19.06*side,1.39,103.05)
            wrist=(26.16*side,-1.51,84.47)
            add('clavicle'+s,(1.33*side,.07,127.65),shoulder,'chest','Arms')
            add('upper_arm'+s,shoulder,elbow,'clavicle'+s,'Arms')
            add('forearm'+s,elbow,wrist,'upper_arm'+s,'Arms')
            add('hand'+s,wrist,(28.82*side,-2.96,77.93),'forearm'+s,'Arms')
            hip=(6.54*side,.97,85.45)
            knee=(4.47*side,0,47.7)
            ankle=(side*(3.19 if role=='Y' else 2.98),.45,8.6)
            add('thigh'+s,hip,knee,'pelvis','Legs')
            add('shin'+s,knee,ankle,'thigh'+s,'Legs')
            add('foot'+s,ankle,(ankle[0]+.64*side,-11.4,1.3),'shin'+s,'Legs',(0,0,1))
    finally:
        bpy.ops.object.mode_set(mode='OBJECT')
        rig.select_set(False)
        bpy.context.view_layer.objects.active=previous
        for ob in selected:
            ob.select_set(True)
    folders={label:data.collections.new(label) for label in dict.fromkeys(groups.values())}
    for name,group in groups.items():
        b=data.bones[name]
        folders[group].assign(b)
        b.color.palette=('THEME03' if name.endswith('.L') else
                         'THEME04' if name.endswith('.R') else 'THEME09')
        p=rig.pose.bones[name]
        p.rotation_mode='QUATERNION'
        p.lock_scale=(True,True,True)
        if name!='root':
            p.lock_location=(True,True,True)
    return rig


def _mix(a,b,t):
    if t<=0:
        return a
    if t>=1:
        return b
    weights={name:(1-t)*w for name,w in a.items()}
    for name,w in b.items():
        weights[name]=weights.get(name,0.)+t*w
    return weights


def _core(x,y,z):
    """A single waist and neckline field for skin, accents and dress layers."""
    if z<108:
        return _mix({'pelvis':1.},{'spine':1.},blend((z-90.)/12.6))
    if z<120:
        return _mix({'spine':1.},{'chest':1.},blend((z-108.)/9.8))
    if z>=134.:
        return _mix({'neck':1.},{'head':1.},blend((z-134.6)/6.3))
    shoulder=('clavicle.L' if x>0 else 'clavicle.R')
    lateral=blend((abs(x)-1.6)/9.1)*blend((z-119.9)/6.)
    neck=blend((z-128.1)/5.9)*blend((9.-abs(x))/6.)
    return _mix(_mix({'chest':1.},{shoulder:1.},lateral),{'neck':1.},neck)


def _upper(role,x,y,z,sleeve=False):
    s='.L' if x>0 else '.R'
    a=abs(x)
    w=blend((a-8.87-1.03*blend((122.-z)/5.)-.83*blend((z-126.)/3.))/4.89)
    if sleeve:
        # Keep the gathered cap pinned to the shoulder and the hem rigid on the arm.
        w=1.-(1.-w)*(1.-blend((123.6-z)/5.1))
    else:
        w*=blend((6.6-abs(y))/2.4)
        w=max(w,blend((121.-z)/2.3)*blend((a-10.20)/1.84))
    if w<=0:
        return _core(x,y,z)
    depth=(z-103.05)-.347*(a-19.06)+.05*(y-1.39)
    hinge=blend((4.83-depth)/9.66)
    # A rigid bracelet spans the wrist on Yuki. Both its faces get the same
    # hand influence. The skin turns inside it over the carpal bones.
    if role=='Y':
        wrist=.70*blend((97.-z)/7.3)+.30*blend((86.89-z)/2.20)
    else:
        wrist=blend((88.4-z)/3.66)
    arm=_mix({'upper_arm'+s:1.},{'forearm'+s:1.},hinge)
    arm=_mix(arm,{'hand'+s:1.},wrist)
    return _mix(_core(x,y,z),arm,w)


def _leg(s,z):
    if z>55.:
        return _mix({'thigh'+s:1.},{'pelvis':1.},blend((z-78.5)/9.))
    if z<30.:
        return _mix({'foot'+s:1.},{'shin'+s:1.},blend((z-12.1)/6.65))
    return _mix({'shin'+s:1.},{'thigh'+s:1.},blend((z-41.5)/12.4))


def _skin(ob,rig,field):
    """Use rest-space vertex groups ahead of the original subdivision modifiers."""
    groups={}
    full={}
    for v in ob.data.vertices:
        parts=field(*v.co)
        for name,w in parts.items():
            if w<1e-7:
                continue
            if name not in groups:
                groups[name]=ob.vertex_groups.new(name=name)
            if w>.9999999:
                full.setdefault(name,[]).append(v.index)
            else:
                groups[name].add([v.index],w,'REPLACE')
    for name,indices in full.items():
        groups[name].add(indices,1.,'REPLACE')
    ob.parent=rig
    mod=ob.modifiers.new('Body · DQ','ARMATURE')
    mod.object=rig
    mod.use_deform_preserve_volume=True
    mod.use_bone_envelopes=False
    mod.use_vertex_groups=True
    if len(ob.modifiers)>1:
        ob.modifiers.move(len(ob.modifiers)-1,0)


def _rigid(ob,rig,name):
    # Bone parenting uses the tail frame. Inverse rest transform retains all local
    # coordinates, drivers, editable normals, UVs, colors and shape keys.
    b=rig.data.bones[name]
    ob.parent=rig
    ob.parent_type='BONE'
    ob.parent_bone=name
    ob.matrix_parent_inverse=(b.matrix_local @ Matrix.Translation((0,b.length,0))).inverted()


def attach(role,objects):
    """Bind the assembly returned by salon.build(...)[0], once per actor."""
    if role not in ('Y','R'):
        raise ValueError(role)
    objects=list(objects)
    if not objects:
        raise ValueError('Empty assembly')
    for ob in objects:
        if ob.parent and ob.parent.get('atelier_body'):
            return ob.parent
    chunks={c for ob in objects for c in ob.users_collection}
    collection=next((c for c in bpy.data.collections if chunks.issubset(set(c.children))),
                    bpy.context.collection)
    rig=_skeleton(role,collection)
    for ob in objects:
        section=ob.get('section','')
        name=ob.name
        if section=='fingers':
            if ob.type=='ARMATURE' and 'hand_side' in ob:
                _rigid(ob,rig,'hand.L' if ob['hand_side']>0 else 'hand.R')
            elif '.Cuff.' in name and ob.type=='MESH':
                # Keep the original local weights and modifier as reversible data.
                # This band straddles two bones of the body. Skin it on the same
                # field as the forearm; the hand itself remains with its finger rig.
                for mod in ob.modifiers:
                    if mod.type=='ARMATURE' and mod.object and 'hand_side' in mod.object:
                        mod.show_viewport=False
                        mod.show_render=False
                side='.L' if ob.name.endswith('.L') or '.L.' in ob.name else '.R'
                _skin(ob,rig,lambda x,y,z:{'forearm'+side:.30,'hand'+side:.70})
            # Hands and nails retain their individual finger armatures.
        elif section in ('portrait','gaze','hair','kanade','tsumugi'):
            if not ob.parent:
                _rigid(ob,rig,'head')
        elif section=='portamento':
            if '.Yoke' in name:
                _skin(ob,rig,lambda x,y,z:_upper(role,x,y,z))
            elif '.Hosiery.' in name:
                side='.L' if '.Hosiery.L' in name else '.R'
                _skin(ob,rig,lambda x,y,z:_leg(side,z))
            elif '.Pump.' in name or '.Heel.' in name:
                _rigid(ob,rig,'foot.L' if '.Pump.L' in name or '.Heel.L' in name else 'foot.R')
            else:
                _skin(ob,rig,_core)
        elif section=='minuet':
            if '.Puff.Cuff.' in name:
                _rigid(ob,rig,'upper_arm.L' if '.Cuff.L' in name else 'upper_arm.R')
            elif '.Puff.' in name:
                _skin(ob,rig,lambda x,y,z:_upper(role,x,y,z,True))
            elif '.Brooch.' in name or '.Tack.' in name:
                _rigid(ob,rig,'chest')
            elif ob.type=='MESH':
                _skin(ob,rig,_core)
            else:
                _rigid(ob,rig,'spine')
        elif not ob.parent:
            _rigid(ob,rig,'head')
    bpy.context.view_layer.update()
    return rig


def rotate(rig,name,q):
    """Set one FK rotation in rest-actor axes before inheriting the parent pose."""
    b=rig.pose.bones[name]
    r=b.bone.matrix_local.to_quaternion()
    b.rotation_quaternion=r.inverted() @ q @ r


def pose(role,armature,t):
    """One normalized singing gesture. t=0 and t=1 are the original rest pose."""
    rig=armature
    u=max(0.,min(1.,float(t)))
    k=sin(pi*u)**2 if 0.<u<1. else 0.
    lead=1 if role=='Y' else -1
    def turn(name,x=0.,y=0.,z=0.):
        q=Quaternion((0,0,1),radians(k*z)) @ Quaternion((0,1,0),radians(k*y))
        rotate(rig,name,q @ Quaternion((1,0,0),radians(k*x)))
    turn('spine',.6,lead*.68,lead*2.4)
    turn('chest',-.65,-lead*.58,lead*3.6)
    turn('neck',.73,-lead*1.1,lead*1.35)
    turn('head',.56,-lead*1.0,lead*2.3)
    for side,s in ((1,'.L'),(-1,'.R')):
        if side==lead:
            turn('clavicle'+s,-1.3,-2.*side,-2.*side)
            turn('upper_arm'+s,-33.,-5.*side,-6.*side)
            turn('forearm'+s,-71.,3.*side,-13.*side)
            turn('hand'+s,-6.,4.*side,-6.*side)
        else:
            turn('clavicle'+s,0.,-.6*side)
            turn('upper_arm'+s,-6.,-3.4*side)
            turn('forearm'+s,-11.,0.,-2.*side)
            turn('hand'+s,-2.)
    bpy.context.view_layer.update()
    return rig
