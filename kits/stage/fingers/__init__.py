"""Editable five-digit rig for the new Atelier body. No startup files required."""
import bpy,bmesh
from math import sin,cos,pi,tau,radians
from mathutils import Vector,Quaternion
from atelierkit import mesh,mat,skin
from .pattern import D,frame,makepoint,section,bones,hand,Surface

def suffix(side):
    return '.L' if side==1 else '.R'


def solid(name,h,m):
    ob=mesh(name,h.pts,h.faces,m)
    bm=bmesh.new()
    bm.from_mesh(ob.data)
    assert all(e.is_manifold for e in bm.edges) and all(v.is_manifold for v in bm.verts),name
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    if bm.calc_volume(signed=True)<0:
        bmesh.ops.reverse_faces(bm,faces=list(bm.faces))
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()
    return ob


def skeleton(role,side):
    ex=suffix(side)
    title=role+'.Fingers'+ex
    rig=bpy.data.objects.new(title,bpy.data.armatures.new(title))
    bpy.context.collection.objects.link(rig)
    rig.data.display_type='STICK'
    rig['hand_side']=side
    rig['role']=role
    rig['units']='cm'
    old=bpy.context.view_layer.objects.active
    selected=list(bpy.context.selected_objects)
    for ob in selected:ob.select_set(False)
    bpy.context.view_layer.objects.active=rig
    rig.select_set(True)
    w=makepoint(side)
    S,U,V=frame(side)
    bpy.ops.object.mode_set(mode='EDIT')
    try:
        for name,parent,head,tail in bones():
            b=rig.data.edit_bones.new(name+ex)
            b.head=w(*head)
            b.tail=w(*tail)
            x=U*side
            if name.startswith('thumb'):
                x=(U*.74+V*.67)*side
            b.align_roll(x.cross(b.tail-b.head).normalized())
            if parent:
                b.parent=rig.data.edit_bones[parent+ex]
                if (b.head-b.parent.tail).length<1e-5:b.use_connect=True
    finally:
        bpy.ops.object.mode_set(mode='OBJECT')
        rig.select_set(False)
        bpy.context.view_layer.objects.active=old
        for ob in selected:ob.select_set(True)
    for bone in rig.data.bones:
        bone.color.palette='THEME04' if bone.name.startswith('arch') else 'THEME03'
    return rig


def bind(ob,h,rig,sub=1):
    ex=suffix(rig['hand_side'])
    groups={name:ob.vertex_groups.new(name=name+ex) for name in sorted({k for w in h.weights for k in w})}
    for i,w in enumerate(h.weights):
        for k,value in w.items():groups[k].add([i],value,'REPLACE')
    ob.parent=rig
    m=ob.modifiers.new('Finger weights','ARMATURE')
    m.object=rig
    m.use_deform_preserve_volume=False
    if sub:
        m=ob.modifiers.new('Silhouette','SUBSURF')
        m.levels=m.render_levels=sub
        m.show_only_control_edges=True


def correct(ob,h,rig):
    # Each key compensates the transverse shrink of a two-bone hinge at a sample angle.
    # At the joint center this factor is 1/cos(bend/2), varying with the actual weights.
    ex=suffix(rig['hand_side'])
    ob.shape_key_add(name='Basis',from_mix=False)
    for d in D+('thumb',):
        for j in (2,3):
            name=f'{d}.{j:02}'
            prev=f'{d}.{j-1:02}'
            pivot=rig.data.bones[name+ex]
            axis=pivot.matrix_local.col[0].xyz
            ref=radians(78 if j==2 and d!='thumb' else 51)
            k=ob.shape_key_add(name=f'{d} / '+('PIP' if j==2 else 'DIP') if d!='thumb'
                               else ('Thumb / MCP' if j==2 else 'Thumb / IP'),from_mix=False)
            for i,weights in enumerate(h.weights):
                t=weights.get(name,0.)
                if t<=0 or weights.get(prev,0.)<=0:continue
                scale=(1-4*t*(1-t)*sin(ref*.5)**2)**(-.5)
                p=Vector(h.pts[i])-pivot.head_local
                k.data[i].co+=(p-axis*axis.dot(p))*(scale-1)*.90
            fc=k.driver_add('value')
            dv=fc.driver
            dv.type='SCRIPTED'
            var=dv.variables.new()
            var.name='bend'
            var.type='TRANSFORMS'
            tr=var.targets[0]
            tr.id=rig
            tr.bone_target=name+ex
            tr.transform_type='ROT_X'
            tr.transform_space='LOCAL_SPACE'
            tr.rotation_mode='SWING_TWIST_X'
            x=f'min(1,max(0,bend/{ref:.9f}))'
            dv.expression=f'{x}*{x}'
            assert dv.is_simple_expression


def cuff(rig,side):
    ex=suffix(side)
    pink=mat('Y.Cuff.Rose','#EA8DA9','satin',shadow='#BE6286')
    hem=mat('Y.Cuff.Porcelain','#FFFAFA','cloth',shadow='#D6CEDC')
    def sew(title,section_profile,m,fold):
        h=Surface()
        rows=[]
        for z,dr,amount in section_profile:
            row=[]
            for i in range(112):
                a=i*tau/112
                wave=cos(14*a+.18*sin(3*a))
                t=z+amount*(.092*wave+.027*sin(4*a))+.34*cos(a)-.18*sin(a)
                x,y,r,d=section(t)
                bulge=dr+amount*(.060*wave+.013*sin(6*a))
                p=(side*(x+(r+bulge)*cos(a)),y+(d+bulge)*sin(a),t)
                row.append(h.add(p,{'wrist':1},'band'))
            if rows:h.bridge(rows[-1],row)
            rows.append(row)
        h.bridge(rows[-1],rows[0])
        ob=solid('Y.Cuff.'+title+ex,h,m)
        bind(ob,h,rig)
        return ob
    sew('Rose',[(84.36,.13,0),(84.34,.215,0),(84.39,.235,0),(84.56,.215,0),
          (85.2,.173,0),(86.55,.162,0),(88.10,.188,0),(88.43,.22,0),
          (88.53,.23,0),(88.58,.156,0),(88.45,.09,0),(84.46,.07,0)],pink,0)
    for sign,z,tag in [(-1,84.4,'Below'),(1,88.54,'Above')]:
        pleats=[(-.09,.134,0),(-.015,.231,.06),(.12,.26,.33),(.39,.334,.92),
                (.53,.355,1.),(.58,.303,1.),(.50,.21,.90),(.16,.145,.26),(-.02,.088,0)]
        sew(tag,[(z+sign*v,r,wave) for v,r,wave in pleats],hem,1)


def rest_pose(rig):
    side=int(rig['hand_side'])
    ex=suffix(side)
    role=rig['role']
    sf=1 if role=='Y' else .88
    for i,name in enumerate(D):
        def quaternion(flex,splay=0):
            return Quaternion((0,0,1),radians(-splay*side))@Quaternion((1,0,0),radians(flex))
        rig.pose.bones['arch.'+name+ex].rotation_quaternion=quaternion([0,0,1.4,2.6][i])
        for j,angle in enumerate([(7.6,17.8,10.),(5.,19.,9.),(6.,21.,11.),(7.,16.,10.)][i]):
            spread=[-2.2,-.45,1.45,3.1][i] if j==0 else 0.
            rig.pose.bones[f'{name}.{j+1:02}'+ex].rotation_quaternion=quaternion(angle*sf,spread)
    for j,angle in enumerate([0.,-.4,1.]):
        rig.pose.bones[f'thumb.{j+1:02}'+ex].rotation_quaternion=Quaternion((1,0,0),radians(angle))


def build_side(role,side):
    ex=suffix(side)
    rig=skeleton(role,side)
    m=skin() if role=='Y' else mat('Silk.Glove','#BBC7EF','satin',shadow='#8C99CB')
    h=hand(side,role)
    ob=solid(role+'.Hand'+ex,h,m)
    ob['part']='hand'
    attr=ob.data.attributes.new('digit','INT','POINT')
    attr.data.foreach_set('value',[(D+('thumb',)).index(n)+1 if n in D+('thumb',) else 0 for n in h.regions])
    bind(ob,h,rig)
    correct(ob,h,rig)
    for name,patch in h.nails:
        nail=solid(role+'.Nail.'+name+ex,patch,mat('Y.Nail.Pearl','#F6CFCA','satin',shadow='#D59CA0'))
        nail['part']='nail'
        bind(nail,patch,rig)
    if role=='Y':cuff(rig,side)
    rest_pose(rig)
    return rig


def build(role):
    if role not in ('Y','R'):raise ValueError(role)
    return tuple(build_side(role,s) for s in (1,-1))
