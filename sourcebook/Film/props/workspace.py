"""Static, editable prop kit. Authored in cm, Blender internal metres."""
import os,sys
from pathlib import Path
from math import radians
import bpy
import numpy as np
from mathutils import Vector
here=Path(__file__).resolve().parent
def linear(x):return x/12.92 if x<.04045 else ((x+.055)/1.055)**2.4
mats={}
def ink(x,screen=False):
    key=float(x) if not screen else 'Screen'
    if key in mats:return mats[key]
    c=linear(float(x))
    m=bpy.data.materials.new('Screen | assign live picture' if screen else 'Ink %03d'%round(x*255))
    m.diffuse_color=(c,c,c,1)
    if m.node_tree is None:m.use_nodes=True
    nt=m.node_tree;nt.nodes.clear()
    shader=nt.nodes.new('ShaderNodeEmission')
    shader.inputs['Color'].default_value=(c,c,c,1)
    output=nt.nodes.new('ShaderNodeOutputMaterial');output.location=(320,0)
    nt.links.new(shader.outputs[0],output.inputs['Surface'])
    if screen:
        uv=nt.nodes.new('ShaderNodeUVMap');uv.uv_map='Screen';uv.location=(-700,0)
        pic=nt.nodes.new('ShaderNodeTexImage');pic.label='Live performance / select source';pic.location=(-395,0);pic.extension='EXTEND'
        nt.links.new(uv.outputs[0],pic.inputs[0])
    mats[key]=m
    return m
def add(scene,source,title,offset,angle=0,reuse=None):
    q=np.load(here/(source+'.npz'))
    col=bpy.data.collections.new(title);scene.collection.children.link(col)
    root=bpy.data.objects.new(title,None)
    root.empty_display_size=.047;root.location=Vector(offset)*.01
    root.rotation_euler.y=radians(angle);root['units']='cm'
    col.objects.link(root)
    names=q['names'];ranges=q['ranges'];verts=q['verts'];tri=q['tris'];val=q['value'];uv=q['uv'];p=q['part']
    shared={}
    for i,(name,(part,a,b)) in enumerate(zip(names,ranges)):
        name=str(name);part=int(part)
        _,vend,fend=ranges[i+1] if i+1<len(ranges) else (0,len(verts),len(tri))
        ispicture=source=='crt' and part==1
        points=verts[a:vend]
        cells=tri[b:fend]
        base=q['dials'][part-3] if source=='crt' and part in [3,4] else np.zeros(3,'f')
        assert cells.min()>=a and cells.max()<vend
        assert np.all(p[a:vend]==part)
        if reuse is not None:mesh=reuse[name]
        else:
            mesh=bpy.data.meshes.new(name)
            xyz,rev=np.unique(points,axis=0,return_inverse=True)
            faces=rev.ravel()[cells-a]
            if ispicture:
                xyz=points
                faces=cells-a
            mesh.from_pydata(((xyz-base)*.01).tolist(),[],faces.tolist())
            pal,idx=np.unique(val[cells[:,0]],return_inverse=True)
            for tone in pal:mesh.materials.append(ink(tone,ispicture))
            mesh.polygons.foreach_set('material_index',idx.astype('i').ravel())
            if ispicture:
                layer=mesh.uv_layers.new(name='Screen')
                corners=uv[cells].reshape(-1,2)
                corners[:,1]=1.-corners[:,1]
                layer.data.foreach_set('uv',corners.ravel())
            if mesh.validate(verbose=True):raise ValueError(name)
            mesh.update()
        obj=bpy.data.objects.new(name,mesh);obj.parent=root
        obj.location=Vector(base)*.01
        obj['part']=part;col.objects.link(obj)
        shared[name]=mesh
    return shared
def main():
    print('PID',os.getpid(),bpy.app.version_string,flush=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    scene=bpy.context.scene;scene.name='POWDER SNOW | Props'
    scene.unit_settings.system='METRIC';scene.unit_settings.length_unit='CENTIMETERS'
    scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=24
    scene.cycles.max_bounces=0;scene.cycles.use_denoising=False
    scene.render.threads_mode='FIXED';scene.render.threads=2
    scene.render.resolution_x=1920;scene.render.resolution_y=1080;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.render.filepath='//proofs/Props_'
    scene.view_settings.view_transform='Standard';scene.view_settings.look='None'
    world=bpy.data.worlds.new('Paper');scene.world=world
    if world.node_tree is None:world.use_nodes=True
    world.node_tree.nodes.get('Background').inputs['Color'].default_value=(1,1,1,1)
    add(scene,'crt','01 | CRT',(-33,0,25.45))
    add(scene,'tally','02 | A lamp',(20,9,5))
    master=add(scene,'mic','03 | Microphone R',(12,-1,48),-18)
    add(scene,'mic','04 | Microphone Y',(28,-1,48),18,reuse=master)
    add(scene,'medal','05 | Award',(53,-1,17))
    cam=bpy.data.cameras.new('Presentation')
    cam.type='ORTHO';cam.ortho_scale=1.56
    obj=bpy.data.objects.new('Presentation',cam);scene.collection.objects.link(obj);scene.camera=obj
    obj.location=(.14,-2.8,.65)
    obj.rotation_euler=(Vector((0,0,.35))-obj.location).to_track_quat('-Z','Y').to_euler()
    cam.clip_start=.02
    info=bpy.data.texts.new('说明 • Prop kit')
    info.write('''POWDER SNOW | 可编辑舞台道具
每件均由独立空物体归组。场景仅为并排检视，定位以各组原点为准。
CRT 以正面凸屏中心为原点，Screen UV 已转到 Blender 左下坐标。
把动图指定给 Screen 材质的图像节点，再将其颜色输出接到自发光输入。
两支话筒共享网格并独立变换。奖牌有可单独隐藏的绳带，中央手写字为几何笔画。
''')
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type!='VIEW_3D':continue
            sp=area.spaces.active;sp.overlay.show_overlays=False;sp.shading.type='SOLID';sp.shading.light='FLAT';sp.shading.color_type='MATERIAL'
            sp.shading.background_type='VIEWPORT';sp.shading.background_color=(1,1,1)
            sp.region_3d.view_perspective='CAMERA';sp.region_3d.view_camera_zoom=6.
    print('mesh objects',sum(o.type=='MESH' for o in scene.objects),'shared meshes',len(bpy.data.meshes))
    bpy.ops.wm.save_as_mainfile(filepath=str(here/'Props.blend'),compress=True)
main()
