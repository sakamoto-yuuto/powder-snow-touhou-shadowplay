"""Bake an isolated articulated test coupon. Run in factory-startup background Blender."""
import json
import math
import os
from pathlib import Path
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent
print('build PID', os.getpid(), 'Blender', bpy.app.version_string, flush=True)
if not bpy.app.background or bpy.data.filepath:
    raise RuntimeError('Run with -b --factory-startup')
data = json.loads((ROOT/'clip.json').read_text(encoding='utf-8'))
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = data['fps']
scene.unit_settings.system = 'METRIC'
scene.unit_settings.scale_length = .01
scene.unit_settings.length_unit = 'CENTIMETERS'
scene.frame_start, scene.frame_end = 0, len(data['frames'])-1
bpy.context.preferences.filepaths.save_version = 0
for t,label in [(0,'Open'),(30,'Contact'),(60,'Release'),(90,'Open')]:
    scene.timeline_markers.new(label, frame=t)


def add(name, block):
    ob = bpy.data.objects.new(name, block)
    scene.collection.objects.link(ob)
    return ob


def material(obj, label, rgb):
    mat = bpy.data.materials.new(label)
    mat.diffuse_color = (*rgb,1.)
    obj.data.materials.append(mat)
    obj.color = mat.diffuse_color


rod = data['rod']
bpy.ops.mesh.primitive_cylinder_add(vertices=128, radius=rod['radius']/10,
    depth=8, location=(rod['x']/10, rod['y']/10, 0))
cyl = bpy.context.object
cyl.name = 'Rod'
cyl.select_set(False)
material(cyl, 'Brass', (.75,.37,.075))

rig = add('Flex', bpy.data.armatures.new('Hand / 4 x 3'))
rig.data.display_type = 'STICK'
rig.show_in_front = True
rig.select_set(True)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode='EDIT')
for i,f in enumerate(data['fingers']):
    x, z, prev = f['base_x'], f['z']/10, None
    for j,L in enumerate(f['lengths']):
        b = rig.data.edit_bones.new(data['bones'][3*i+j])
        b.head = (x/10,0,z)
        x += L
        b.tail = (x/10,0,z)
        b.align_roll(Vector((0,1,0)))
        if prev:
            b.parent, b.use_connect = prev, True
        prev = b
bpy.ops.object.mode_set(mode='OBJECT')
for b in rig.data.bones:
    assert b.matrix_local.col[0].z > .99999
for frame, qs in enumerate(data['frames']):
    for key, q in zip(data['bones'], qs, strict=True):
        p = rig.pose.bones[key]
        p.rotation_mode = 'QUATERNION'
        p.rotation_quaternion = q
        p.keyframe_insert(data_path='rotation_quaternion', frame=frame, group=key)
action = rig.animation_data.action
action.name = 'Four fingers / wrap and release'
for layer in action.layers:
    for strip in layer.strips:
        for bag in strip.channelbags:
            for fc in bag.fcurves:
                for k in fc.keyframe_points:
                    k.interpolation = 'LINEAR'


def finger(i, f, n=24):
    # Rings in the yz plane. Palm side = row 0. Flat end cap kept outside contact.
    r = f['radius']
    joints = [0.]
    for L in f['lengths']:
        joints.append(joints[-1]+L)
    blend = 6.5
    stations = [0.]
    for x,length in zip(joints,f['lengths']):
        count = math.ceil(length)
        stations += [x+length*k/count for k in range(1,count+1)]
    stations = sorted(set(stations+[x+t for x in joints[1:3] for t in (-blend,blend)]))
    vertices, faces = [], []
    for k,x in enumerate(stations):
        for j in range(n):
            a = math.tau*j/n
            vertices.append(((x+f['base_x'])/10, r*math.cos(a)/10,
                             (f['z']+r*math.sin(a))/10))
            if k:
                u,v = (k-1)*n+j, (k-1)*n+(j+1)%n
                faces.append((u,v,v+n,u+n))
    faces += [tuple(reversed(range(n))), tuple(range(len(vertices)-n,len(vertices)))]
    mesh = bpy.data.meshes.new(f['name']+' / rings')
    mesh.from_pydata(vertices, [], faces)
    if mesh.validate():
        raise RuntimeError('Bad mesh')
    mesh.update()
    ob = add(f['name'],mesh)
    for p in mesh.polygons:
        p.use_smooth = len(p.vertices)==4
    ob['sides'], ob['stations_mm'] = n, stations
    groups = [ob.vertex_groups.new(name=name) for name in data['bones'][i*3:i*3+3]]
    for k,x in enumerate(stations):
        a,b = [max(0.,min(1.,.5+(x-joint)/(2*blend))) for joint in joints[1:3]]
        for g,w in zip(groups,(1-a, a-b, b)):
            if w > 0:
                g.add(list(range(k*n,(k+1)*n)),w,'REPLACE')
    mod = ob.modifiers.new('Skin','ARMATURE')
    mod.object, mod.use_deform_preserve_volume = rig, True
    material(ob, 'Jade '+str(i+1),[(.12,.55,.57),(.28,.78,.66),(.19,.56,.74),(.31,.42,.65)][i])
    return len(vertices)


nv = sum(finger(i,f) for i,f in enumerate(data['fingers']))
scene.frame_set(45)
for s in bpy.data.screens:
    for ar in s.areas:
        if ar.type=='VIEW_3D':
            v = ar.spaces.active
            v.shading.color_type = 'MATERIAL'
            v.overlay.show_floor = False
            v.region_3d.view_distance = 15.
            v.region_3d.view_location = (2.,2.,0.)
            v.region_3d.view_rotation = Vector((.48,-.70,-1.)).to_track_quat('-Z','Y')
            v.region_3d.view_perspective = 'ORTHO'
print('Vertices',nv,'bones',len(rig.pose.bones),'frames',len(data['frames']))
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Grip.blend'), compress=True)
