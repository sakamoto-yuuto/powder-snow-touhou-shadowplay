"""Run headlessly with -- role tag [full] [render] [quick]. No files outside this folder."""
import sys,os,json
from pathlib import Path
from types import SimpleNamespace
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
import bpy,numpy as np
from mathutils import Vector,Matrix,Quaternion
from mathutils.bvhtree import BVHTree
import salon
salon.log=lambda *args:print(*args,flush=True)
from orchestra import attach,pose,rotate
args=sys.argv[sys.argv.index('--')+1:]
role,tag=args[:2]
parts=('portrait,gaze,hair,' if 'full' in args else '')+'portamento,minuet,fingers'
out=here/(tag+'-'+role)
scene=bpy.context.scene
for ob in scene.objects:
    ob.hide_render=True
obs,group,hashes=salon.build(role,SimpleNamespace(parts=parts))
byname={ob.name:ob for ob in obs}
def meshpoints(ob):
    dg=bpy.context.evaluated_depsgraph_get()
    obj=ob.evaluated_get(dg)
    me=obj.data
    pts=np.empty((len(me.vertices),3),dtype='f')
    me.vertices.foreach_get('co',pts.ravel())
    m=np.array(obj.matrix_world,dtype='f')
    return pts@m[:3,:3].T + m[:3,3]

def snapshot():
    return {ob.name:meshpoints(ob) for ob in obs if ob.type=='MESH'}

def digest():
    import hashlib
    h=hashlib.sha256()
    def put(a,key,size,k='f'):
        v=np.empty(len(a)*size,k)
        a.foreach_get(key,v)
        h.update(v.tobytes())
    for ob in obs:
        if ob.type!='MESH':
            continue
        me=ob.data
        put(me.vertices,'co',3)
        put(me.polygons,'material_index',1,'i')
        h.update(str(tuple(m.name for m in me.materials)).encode())
        for c in me.color_attributes:
            put(c.data,'color',4)
        if me.shape_keys:
            for key in me.shape_keys.key_blocks:
                put(key.data,'co',3)
                h.update(str((key.name,round(key.value,5))).encode())
    return h.hexdigest()

def delta(original):
    values={}
    for name,start in original.items():
        pts=meshpoints(byname[name])
        assert pts.shape==start.shape,name
        if len(start):
            values[name]=float(np.linalg.norm(pts-start,axis=1).max())
    return dict(sorted(values.items(),key=lambda item:-item[1])[:6])

initial=snapshot()
before=digest()
rig=attach(role,obs)
rest=delta(initial)
after=digest()
print('AT BIND',rest,'digest',before==after,'bones',list(rig.data.bones.keys()),flush=True)
print('Missing parents',[ob.name for ob in obs if not ob.parent],flush=True)
print('Groups',group.name,rig.users_collection[0].name,flush=True)
print('Orphan weights',[(ob.name,len([v for v in ob.data.vertices if not v.groups]))
                      for ob in obs if ob.type=='MESH' and ob.parent_type!='BONE'
                      and any(not v.groups for v in ob.data.vertices)],flush=True)
pose(role,rig,.5)
for s in ('.L','.R'):
    hand=byname[role+'.Fingers'+s]
    b=rig.pose.bones['hand'+s]
    print(s,'hand matrix',hand.matrix_world.translation,'Wrist delta',
          (hand.matrix_world@hand.pose.bones['wrist'+s].head-b.head).length,flush=True)
pose(role,rig,1.)
roundtrip=delta(initial)
print('RESTORED',roundtrip,flush=True)
report=dict(bind=rest,roundtrip=roundtrip,sha_before=before,sha_after=after,
            object_count=len(obs),bone_count=len(rig.data.bones))
out.with_suffix('.json').write_text(json.dumps(report,indent=1),encoding='utf-8')
assert before==after
assert max(rest.values())<.0005 and max(roundtrip.values())<.0005


def validate(t):
    import bmesh
    from functools import lru_cache
    pose(role,rig,t)
    dg=bpy.context.evaluated_depsgraph_get()
    @lru_cache(None)
    def geo(ob):
        obj=ob.evaluated_get(dg)
        bm=bmesh.new()
        bm.from_mesh(obj.data)
        bm.transform(obj.matrix_world)
        bm.normal_update()
        bm.faces.ensure_lookup_table()
        return bm,BVHTree.FromBMesh(bm)
    def crossings(a,b):
        ia,ib=geo(a),geo(b)
        return ia[1].overlap(ib[1])
    def self_cross(ob):
        bm,tree=geo(ob)
        pairs=[(a,b) for a,b in tree.overlap(tree) if a<b and
               not set(bm.faces[a].verts).intersection(bm.faces[b].verts)]
        return len(pairs)
    yoke=byname[role+'.Port.Yoke']
    skin=geo(yoke)[1]
    body=byname[role+'.M.'+('Tulle.Basque' if role=='Y' else 'Lily.Bodice')]
    skirt=[ob for ob in obs if ob.get('section')=='minuet' and
           any(k in ob.name for k in ('layer','Petticoat','Pleats'))]
    weights={}
    for s in ('.L','.R'):
        hand=byname[role+'.Fingers'+s]
        palm=byname[role+'.Hand'+s]
        b=rig.pose.bones['hand'+s]
        original=initial[palm.name]
        # Both the wrist centre and the surrounding, non-coplanar skin ring must follow.
        sample=(original[:,2]>84.26)&(original[:,2]<84.61)
        edge=meshpoints(palm)[sample]
        distances=np.array([skin.find_nearest(pt)[3] for pt in edge])
        wt=hand.matrix_world@hand.pose.bones['wrist'+s].head
        weights[s]={'wrist_error':(wt-b.head).length,
                    'hand_shell_to_arm_p95':float(np.quantile(distances,.95)),
                    'hand_shell_to_arm_max':float(distances.max()),
                    'hand_to_arm_hits':len(crossings(yoke,palm)),
                    'hand_to_skirt_hits':sum(len(crossings(palm,v)) for v in skirt)}
        if role=='Y':
            band=byname['Y.Cuff.Rose'+s]
            weights[s]['band_self']=self_cross(band)
            weights[s]['band_contacts']=sum(len(crossings(m,yoke)) for m in
                    [band,byname['Y.Cuff.Below'+s],byname['Y.Cuff.Above'+s]])
            weights[s]['band_to_hand']=sum(len(crossings(m,palm)) for m in
                    [band,byname['Y.Cuff.Below'+s],byname['Y.Cuff.Above'+s]])
            puff=byname['Y.M.Puff'+s]
            cuff=byname['Y.M.Puff.Cuff'+s]
            weights[s]['sleeve_edge_contacts']=len(crossings(cuff,puff))
            weights[s]['cuff_contacts']=len(crossings(cuff,yoke))
    selfcheck={ob.name:self_cross(ob) for ob in obs if ob in (body,yoke)
               or '.M.Puff.' in ob.name or '.Port.Hosiery.' in ob.name}
    hard=[]
    # The inner lining is expected to sit inside the skin. Check the points of the
    # outside surface with their own outward normals for any protruding skin.
    outer=[]
    bmesh_body,_=geo(body)
    for f in bmesh_body.faces:
        c=f.calc_center_median()
        if f.normal.dot(Vector((c.x,c.y,0.)))<2. or c.z<105:
            continue
        # Deliberate seam allowance at the armpit is enclosed by the puff sleeve.
        # Test centre front and back with the same rest-vertex window for each pose.
        cr=initial[body.name][f.verts[0].index]
        if abs(cr[0])>8.5:
            continue
        loc,n,_,dist=skin.find_nearest(c)
        if n.dot(f.normal)<.3 or dist>.86:
            continue
        pen=n.dot(c-loc)
        if pen<-.024:
            outer.append((round(pen,4),[round(v,2) for v in c]))
    for ob in obs:
        if ob.type!='MESH':
            continue
        if ob.get('section')=='hair' and initial[ob.name][:,2].min()<133.:
            for part in [yoke,body]+[v for v in obs if '.M.Bow.' in v.name or '.M.Puff.' in v.name]:
                n=len(crossings(ob,part))
                if n:hard.append([ob.name,part.name,n])
    skirt_hits=sum(len(crossings(leg,v)) for leg in obs if '.Port.Hosiery.' in leg.name for v in skirt)
    entry=dict(t=t,joints=weights,self_crossings=selfcheck,
               bodice_centre_buried=len(outer),exposure_examples=sorted(outer)[:5],
               skirt_to_legs=skirt_hits,hair_contacts=hard)
    print('SAMPLE',t,'Self',sum(selfcheck.values()),'Centre',len(outer),'Hair',len(hard),
          'Skirt',skirt_hits,'Wrist',[x['wrist_error'] for x in weights.values()],flush=True)
    geo.cache_clear()
    return entry


def render(t):
    from math import radians,sin,cos
    pose(role,rig,t)
    if 'full' in args:
        salon.setface(role,.09,.39,.18,.16)
    scene.render.engine='CYCLES'
    scene.cycles.device='CPU'
    scene.cycles.samples=2
    scene.cycles.use_denoising=False
    scene.cycles.max_bounces=0
    scene.render.threads_mode='FIXED'
    scene.render.threads=2
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGB'
    scene.view_settings.view_transform='Standard'
    scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.11,.13,.18,1.)
    for mat in bpy.data.materials:
        if not mat.node_tree or 'Material Output' not in mat.node_tree.nodes:
            continue
        nt=mat.node_tree
        n=nt.nodes.new
        link=nt.links.new
        geo=n('ShaderNodeNewGeometry')
        dot=n('ShaderNodeVectorMath')
        dot.operation='DOT_PRODUCT'
        dot.inputs[1].default_value=(-.53,-.71,.46)
        link(geo.outputs['Normal'],dot.inputs[0])
        tone=n('ShaderNodeMapRange')
        tone.inputs[1].default_value=-.42
        tone.inputs[2].default_value=.76
        tone.inputs[3].default_value=.39
        tone.inputs[4].default_value=1.09
        link(dot.outputs[1],tone.inputs[0])
        emit=n('ShaderNodeEmission')
        if mat.get('tone')!='ink':
            link(tone.outputs[0],emit.inputs[1])
        emit.inputs[0].default_value=mat.diffuse_color
        if 'Iris Wash' in nt.nodes:
            link(nt.nodes['Iris Wash'].outputs[0],emit.inputs[0])
        elif mat.get('tone')=='hair':
            paint=n('ShaderNodeVertexColor')
            paint.layer_name='Wash'
            tint=n('ShaderNodeMixRGB')
            tint.blend_type='MULTIPLY'
            tint.inputs[1].default_value=mat.diffuse_color
            link(paint.outputs['Alpha'],tint.inputs[0])
            link(paint.outputs['Color'],tint.inputs[2])
            link(tint.outputs[0],emit.inputs[0])
        link(emit.outputs[0],nt.nodes['Material Output'].inputs[0])
    cam=bpy.data.cameras.new('Inspection')
    cam.type='ORTHO'
    ob=bpy.data.objects.new('Inspection',cam)
    scene.collection.objects.link(ob)
    scene.camera=ob
    for theta in ((82,) if 'solo' in args else (0,47)):
        angle=radians(theta*(1 if role=='Y' else -1))
        vec=Vector((sin(angle),-cos(angle),.032))
        center=Vector((0,-3.,115. if 'full' in args else 105.))
        ob.location=center+vec*330.
        ob.rotation_euler=(-vec).to_track_quat('-Z','Y').to_euler()
        scene.render.resolution_x=550
        scene.render.resolution_y=700
        cam.ortho_scale=112. if 'full' in args else 94.
        scene.render.filepath=str(out)+f'-{theta}.png'
        bpy.ops.render.render(write_still=True)


if 'full' in args:
    # Rigid placement and expression controls are independent of the body pose.
    from math import radians
    transform=Matrix.Translation((22.35,-3.,.63)) @ Matrix.Rotation(.24,4,'Z') @ Matrix.Scale(1.025,4)
    rig.matrix_world=transform
    bpy.context.view_layer.update()
    m=np.array(transform,dtype='f')
    placed={k:v@m[:3,:3].T+m[:3,3] for k,v in initial.items()}
    report['placement_delta']=delta(placed)
    assert max(report['placement_delta'].values())<.001
    del placed
    rig.matrix_world=Matrix.Identity(4)
    bpy.context.view_layer.update()
    before_face=snapshot()
    salon.setface(role,.9,.61,.26,.14)
    report['control_motion_cm']={}
    for section in ('gaze','portrait'):
        entries=[float(np.linalg.norm(meshpoints(ob)-before_face[ob.name],axis=1).max())
                 for ob in obs if ob.type=='MESH' and ob.get('section')==section and len(before_face[ob.name])]
        report['control_motion_cm'][section]=max(entries)
        assert max(entries)>.025
    salon.setface(role)
    del before_face
    print('Placement',report['placement_delta'],'controls',report['control_motion_cm'],flush=True)
if 'legs' in args:
    # Small hip, knee and ankle rotations, including the toe boxes and heel seats.
    from math import radians
    report['leg_test']={}
    for side in ('.L','.R'):
        for name,deg in (('thigh',-8.),('shin',15.),('foot',-7.)):
            rotate(rig,name+side,Quaternion((1,0,0),radians(deg)))
        bpy.context.view_layer.update()
        hose=byname[role+'.Port.Hosiery'+side]
        shoe=byname[role+'.Port.Pump'+side]
        heel=byname[role+'.Port.Heel'+side]
        delta_foot=shoe.matrix_world
        X=np.array(delta_foot,dtype='f')
        maxdiff=0.
        for ob in (hose,shoe,heel):
            prev=initial[ob.name]
            expected=prev@X[:3,:3].T+X[:3,3]
            subset=prev[:,2]<10.6
            maxdiff=max(maxdiff,float(np.linalg.norm(meshpoints(ob)[subset]-expected[subset],axis=1).max()))
        report['leg_test'][side]=dict(foot_rigid_max=maxdiff,heel_displacement=delta_foot.translation.length)
        assert maxdiff<.002 and delta_foot.translation.length>.05
        for name in ('thigh','shin','foot'):
            rig.pose.bones[name+side].rotation_quaternion=Quaternion()
        bpy.context.view_layer.update()
    print('Leg joints',report['leg_test'],flush=True)
if 'solo' in args:
    import solo
    solo.equip(role,obs,rig)
    pose=lambda role,rig,t:solo.perform(rig,t)
if 'check' in args:
    times=(0.,.125,.25,.375,.5) if 'sweep' in args else (0.,.25,.5)
    report['probe']=[validate(t) for t in ((0.,.2,.4,.5,.6,.75,1.) if 'solo' in args else times)]
    out.with_suffix('.json').write_text(json.dumps(report,indent=1),encoding='utf8')
    for r in report['probe']:
        assert r['skirt_to_legs']==0 and not any(r['self_crossings'].values()),r
        assert not r['bodice_centre_buried'],r
        for s,v in r['joints'].items():
            assert v['wrist_error']<.0005 and v['hand_to_arm_hits']>0,r
            assert v['hand_to_skirt_hits']==0 and v['hand_shell_to_arm_p95']<.05,r
            if role=='Y':
                assert v['band_self']==0 and v['band_contacts']==0 and v['band_to_hand']==0,r
                assert v['sleeve_edge_contacts']>0 and v['cuff_contacts']>0,r
if 'render' in args:
    render(.5)
