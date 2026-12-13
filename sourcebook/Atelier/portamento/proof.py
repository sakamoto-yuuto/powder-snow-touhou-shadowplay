"""Headless Blender 5.2.2 validation and orthographic four-angle turntable, CPU only."""
import sys
sys.dont_write_bytecode = True
import bpy, bmesh, json, os
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from math import cos,sin,pi
here = Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from portamento import build
args = sys.argv[sys.argv.index('--')+1:]
role,tag = args[:2]

def check(obj, evaluated):
    tmp = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()) if evaluated else obj
    bm = bmesh.new()
    bm.from_mesh(tmp.data)
    bm.normal_update()
    tree = BVHTree.FromBMesh(bm)
    bm.faces.ensure_lookup_table()
    pairs = [(i,j) for i,j in tree.overlap(tree)
             if i<j and not set(bm.faces[i].verts).intersection(bm.faces[j].verts)]
    report = dict(V=len(bm.verts),F=len(bm.faces), nonmanifold=sum(not v.is_manifold for v in bm.verts),
                  bad_edges=sum(not e.is_contiguous for e in bm.edges),
                  nonquads=sum(len(f.verts)!=4 for f in bm.faces),
                  euler=len(bm.verts)-len(bm.edges)+len(bm.faces),
                  area_min=min(f.calc_area() for f in bm.faces),
                  volume=bm.calc_volume(signed=True),self_overlaps=len(pairs))
    if pairs:
        report['examples']=[[list(bm.faces[q].calc_center_median()) for q in ij] for ij in pairs[:4]]
    bm.free()
    return report

def stage():
    s = bpy.context.scene
    for o in s.objects:
        o.hide_render = True
    parts = build(role)
    bpy.context.view_layer.update()
    data = {ob.name:[check(ob,False),check(ob,True)] for ob in parts}
    for n,records in data.items():
        for rec in records:
            print(n, {k:round(v,6) if isinstance(v,float) else v
                      for k,v in rec.items() if k!='examples'},flush=True)
    (here/f'{tag}-{role}.json').write_text(json.dumps(data,indent=1), encoding='utf8')
    for key,records in data.items():
        for rec in records:
            if (rec['nonmanifold'] or rec['bad_edges'] or rec['nonquads'] or
                rec['euler']!=2 or rec['volume']<=0 or rec['self_overlaps'] or
                rec['area_min']<1e-6):
                raise RuntimeError((key,rec))
    if 'model' in args:
        from minuet import build as dress
        dress(role)
        if 'hands' in args:
            from fingers import build as hands
            hands(role)
    return s, [o for o in s.objects if not o.hide_render]

def clay(s):
    s.render.engine='CYCLES'
    s.cycles.device='CPU'
    s.cycles.samples=4
    s.cycles.use_denoising=True
    s.cycles.denoiser='OPENIMAGEDENOISE'
    s.cycles.denoising_use_gpu=False
    s.cycles.max_bounces=0
    s.render.threads_mode='FIXED'
    s.render.threads=2
    s.render.resolution_percentage=100
    s.render.image_settings.file_format='PNG'
    s.render.image_settings.color_mode='RGB'
    # Factory startup already supplies a world node tree.
    s.world.node_tree.nodes['Background'].inputs[0].default_value=(.14,.157,.189,1)
    s.world.node_tree.nodes['Background'].inputs[1].default_value=1.
    s.view_settings.view_transform='Standard'
    for pos,col,size in [((-170,-260,280),2.48,.21),((230,-80,110),1.24,.6),((90,150,240),1.94,.39)]:
        sun=bpy.data.lights.new('Light','SUN')
        sun.energy=col
        sun.angle=size
        ob=bpy.data.objects.new('Light',sun)
        s.collection.objects.link(ob)
        ob.rotation_euler=(-Vector(pos)).to_track_quat('-Z','Y').to_euler()
    mat=bpy.data.materials.new('Clay')
    if not mat.node_tree:
        mat.use_nodes=True
    bs=mat.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(.735,.731,.74,1.)
    bs.inputs['Roughness'].default_value=.58
    bs.inputs['Specular IOR Level'].default_value=.21
    bs.inputs['Emission Color'].default_value=(.16,.165,.181,1.)
    bs.inputs['Emission Strength'].default_value=.58
    if 'color' not in args:
        bpy.context.view_layer.material_override=mat
    if 'color' not in args and 'studio' not in args:
        # Analytic, unshadowed clay for the shape pass. Deterministic and CPU friendly.
        s.cycles.samples=2
        s.cycles.use_denoising=False
        nt=mat.node_tree
        n=nt.nodes.new
        link=nt.links.new
        geo=n('ShaderNodeNewGeometry')
        dot=n('ShaderNodeVectorMath')
        dot.operation='DOT_PRODUCT'
        dot.inputs[1].default_value=(-.5,-.69,.53)
        link(geo.outputs['Normal'],dot.inputs[0])
        tone=n('ShaderNodeMapRange')
        tone.inputs[1].default_value=-.6
        tone.inputs[2].default_value=1.0
        tone.inputs[3].default_value=.06
        tone.inputs[4].default_value=.92
        link(dot.outputs[1],tone.inputs[0])
        emit=n('ShaderNodeEmission')
        link(tone.outputs[0],emit.inputs[0])
        link(emit.outputs[0],nt.nodes['Material Output'].inputs[0])

def render(s,parts,mode):
    # Same immutable mesh data under four different whole-actor rotations.
    if mode=='bend':
        target,step,width,height,center_x = 116.,81.,1992,365,0.
    elif mode=='shoulder':
        target,step,width,height,center_x = 124.,42.,1680,376,0.
    elif mode=='ankle':
        target,step,width,height,center_x = 8.5,29.0,1740,340,0.
    elif mode=='calf':
        target,step,width,height,center_x = 31.,29.,1220,731,0.
    elif mode=='shoe':
        target,step,width,height,center_x = 7.25,23.,1680,332,4.5
    else:
        target,step,width,height,center_x = 71.,65.,1820,1038,0.
    if mode in ('ankle','shoe','calf'):
        for ob in parts:
            if 'Yoke' in ob.name or (mode=='shoe' and ob.name.endswith('.R')):
                ob.hide_render=True
    if mode=='shoulder':
        for ob in parts:
            if '.Port.' in ob.name and not any(n in ob.name for n in ('Yoke','Clavicle','Blade')):
                ob.hide_render=True
    camera_data=bpy.data.cameras.new('Proof')
    camera_data.type='ORTHO'
    camera_data.ortho_scale=step*4
    camera=bpy.data.objects.new('Proof',camera_data)
    s.collection.objects.link(camera)
    s.camera=camera
    camera.location=(0,-330,target)
    camera.rotation_euler=(pi/2,0,0)
    s.render.resolution_x=width
    s.render.resolution_y=height
    from mathutils import Matrix
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    static={ob:bpy.data.meshes.new_from_object(ob.evaluated_get(dg)) for ob in parts
            if not ob.hide_render and ob.type in ('MESH','CURVE')}
    for j,ang in enumerate((0,-42,-90,-180)):
        a=ang*pi/180
        for orig in parts:
            if orig not in static:
                continue
            ob=bpy.data.objects.new(orig.name+'.View',static[orig])
            s.collection.objects.link(ob)
            center = -center_x*cos(a)-4.15*sin(a) if mode in ('ankle','shoe','calf') else 0.
            ob.matrix_world=Matrix.Translation(((j-1.5)*step+center,0,0)) @ Matrix.Rotation(a,4,'Z') @ orig.matrix_world
    for orig in parts:
        orig.hide_render=True
    s.render.filepath=str(here/f'{tag}-{role}-{mode}.png')
    bpy.ops.render.render(write_still=True)
if __name__=='__main__':
    s,parts=stage()
    if len(args)>2:
        clay(s)
        render(s,parts,args[2])
