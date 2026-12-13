"""Assemble editable flat-ink grand and the performed 60 Hz animation in Blender."""
from pathlib import Path
import os, math
import bpy
import numpy as np
from mathutils import Vector
here=Path(__file__).resolve().parent
q=np.load(here/'piano.npz')
press=np.load(here/'notes.npz')['press']
B=bpy
def to_linear(v):
    return v/12.92 if v<.04045 else ((v+.055)/1.055)**2.4
def ink(v):
    c=to_linear(v)
    mat=B.data.materials.new('Ink %03d'%round(v*255))
    mat.diffuse_color=(c,c,c,1)
    mat.use_nodes=True
    nt=mat.node_tree
    nt.nodes.clear()
    shader=nt.nodes.new('ShaderNodeEmission')
    shader.inputs['Color'].default_value=(c,c,c,1)
    out=nt.nodes.new('ShaderNodeOutputMaterial')
    out.location=(310,0)
    nt.links.new(shader.outputs[0],out.inputs['Surface'])
    return mat
def action(obj,axis,times,values,label):
    obj.rotation_mode='XYZ'
    obj.rotation_euler[axis]=float(values[0])
    obj.keyframe_insert(data_path='rotation_euler',index=axis,frame=int(times[0]))
    act=obj.animation_data.action
    act.name=label
    fc=act.fcurve_ensure_for_datablock(obj,'rotation_euler',index=axis)
    fc.keyframe_points.add(len(times)-1)
    co=np.stack([times,values],axis=1).astype('f').ravel()
    fc.keyframe_points.foreach_set('co',co)
    for p in fc.keyframe_points:p.interpolation='LINEAR'
    fc.update()
def object_name(m):
    return f'{m:03}  '+('C Db D Eb E F Gb G Ab A Bb B'.split()[m%12])+str(m//12-1)
def origin(part,verts):
    if part>=21:return q['pivots'][part-21]
    if part==1:return q['bench']
    if part in [2,3,4]:return q[{2:'lid_pivot',3:'rod_pivot',4:'rack_pivot'}[part]]
    return np.mean(verts,axis=0)
def clean(verts,tri,colors):
    # Merge coincident corners; remove hidden contact caps shared by stacked layers.
    xyz,order=np.unique(np.round(verts,decimals=5),axis=0,return_inverse=True)
    ix=order.ravel()[tri]
    look={};drop=set()
    for it,f in enumerate(ix):
        k=tuple(sorted(f))
        if k in look:
            previous=look[k]
            if np.array_equal(np.roll(ix[previous],-list(ix[previous]).index(f[0])),f):drop.add(it)
            else:drop.update((it,previous))
        else:look[k]=it
    keep=np.array([i not in drop for i in range(len(tri))])
    return xyz,ix[keep],colors[keep]
def main():
    print('Blender',B.app.version_string,'PID',os.getpid(),flush=True)
    B.ops.wm.read_factory_settings(use_empty=True)
    B.context.preferences.filepaths.save_version=0
    scene=B.context.scene
    scene.name='POWDER SNOW  |  Concert grand'
    scene.unit_settings.system='METRIC';scene.unit_settings.length_unit='CENTIMETERS'
    scene.unit_settings.scale_length=1
    scene.render.fps=60;scene.render.fps_base=1.
    scene.frame_start=0;scene.frame_end=27071
    scene.render.resolution_x=1920;scene.render.resolution_y=1080;scene.render.resolution_percentage=100
    scene.render.engine='CYCLES'
    scene.cycles.device='CPU';scene.cycles.samples=8;scene.cycles.max_bounces=0;scene.cycles.use_denoising=False
    scene.render.threads_mode='FIXED';scene.render.threads=2
    scene.render.image_settings.file_format='PNG'
    scene.render.filepath='//proofs/blender_'
    scene.view_settings.view_transform='Standard'
    scene.view_settings.look='None'
    scene.world=B.data.worlds.new('White stage')
    scene.world.use_nodes=True
    scene.world.node_tree.nodes.get('Background').inputs['Color'].default_value=(1,1,1,1)
    categories={}
    for name in ('01  Cabinet','02  Hinged panels','03  Stringing and iron plate','04  Keyboard','05  Bench','06  Cameras'):
        col=B.data.collections.new(name);categories[int(name[:2])]=col;scene.collection.children.link(col)
    verts=q['verts'].astype(float);tri=q['tris'].astype(int);val=q['value'];parts=q['part']
    names=q['names'];ranges=q['ranges']
    mats={v:ink(float(v)) for v in np.unique(val)}
    total=0;kf=0;moving=0
    for i,(name,(part,a,b)) in enumerate(zip(names,ranges)):
        part=int(part);name=str(name)
        _,vend,fend=ranges[i+1] if i+1<len(ranges) else (0,len(verts),len(tri))
        assert (parts[a:vend]==part).all()
        ticks=tri[b:fend]
        assert ticks.min()>=a and ticks.max()<vend
        base=origin(part,verts[a:vend])
        xyz,cells,colors=clean(verts[a:vend],ticks-a,val[ticks[:,0]])
        local=(xyz-base)*.01
        mesh=B.data.meshes.new(name)
        mesh.from_pydata(local.tolist(),[],cells.tolist())
        lut,inv=np.unique(colors,return_inverse=True)
        for c in lut:mesh.materials.append(mats[c])
        mesh.polygons.foreach_set('material_index',inv.astype('i').ravel())
        changed=mesh.validate(verbose=True)
        if changed:raise ValueError(('mesh validation repaired',name))
        mesh.update()
        total+=len(mesh.polygons)
        obj=B.data.objects.new(object_name(part) if part>=21 else name,mesh)
        category=4 if part>=21 else 5 if part==1 else 2 if part in [2,3,4] else 3 if name.startswith(('Plate','Scale','Soundboard')) else 1
        categories[category].objects.link(obj)
        obj.location=base*.01
        obj['part']=part
        if part>=21:
            obj['midi']=part
            obj['touch_cm']=q['anchors'][part-21].tolist()
            values=press[:,part-21]*float(q['angle'])
            changed=np.flatnonzero(np.abs(np.diff(values))>1e-7)
            if len(changed):
                times=np.unique(np.r_[0,changed,changed+1,len(values)-1]).astype(int)
                action(obj,0,times,values[times],'Key '+object_name(part))
                kf+=len(times);moving+=1
        elif part in [2,3,4]:
            stem,axis,fromsec,tosec={2:('lid',1,442.35,443.83),3:('rod',1,441.37,442.33),4:('rack',0,440.84,441.65)}[part]
            obj['closed_angle_rad']=float(q[stem+'_close'])
            times=np.arange(round(fromsec*60),round(tosec*60)+1)
            x=np.linspace(0.,1.,len(times))
            action(obj,axis,times,obj['closed_angle_rad']*(x*x*(3-2*x)),'Coda | '+stem)
    def camera(name,eye,target,width):
        camera=B.data.cameras.new(name)
        obj=B.data.objects.new(name,camera)
        categories[6].objects.link(obj)
        obj.location=Vector(eye)*.01
        direction=Vector(target)-Vector(eye)
        obj.rotation_euler=direction.to_track_quat('-Z','Y').to_euler()
        camera.sensor_width=36
        camera.lens=36*direction.length/width
        camera.clip_start=.012;camera.clip_end=100.
        camera.display_size=.12
        return obj
    scene.camera=camera('A  |  Concert',(288,370,124),(0,-85,78),486)
    camera('B  |  Cadenza',(-35,31,91),(-12,-4,74),49)
    camera('C  |  Treble',(-42,97,142),(-19,-7,80),92)
    camera('D  |  Overstrung',(-61,-129,150),(17,-171,92),109)
    camera('E  |  Pedals',(-44,92,27),(0,-18,21),74)
    for t,name in [(2.727,'01  First arpeggio'),(6.38,'02  Theme'),(22.305,'03  Left hand'),(66.19,'04  Cadenza'),(73.875,'05  Return'),(126.88,'06  Accents'),(132.46,'07  Song'),(231.5,'08  Interlude'),(344.5,'09  Bridge'),(392.1,'10  Coda'),(438.655,'11  Chime'),(443.83,'12  Close')]:
        scene.timeline_markers.new(name,frame=round(t*60))
    info=B.data.texts.new('READ ME • 演奏与坐标')
    info.write('''POWDER SNOW  |  Concert grand
独立三角钢琴场景。显示为厘米，Blender 内部 1 单位为 1 米。
按 60 帧每秒对齐 Live 原声，0 至 27071 帧，未附音频。
04 Keyboard 集合里每键由 MIDI 号标记，转轴已放至平衡轨。
琴盖、撑杆、谱架各有独立枢轴和片尾收合示范。
Artkeys/ 中的代码、手记与 NPZ 用于重新导出。
独奏按原音手工还原，合奏含按画面需要进行的钢琴缩编。
''')
    scene.frame_set(175)
    for screen in B.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                sp=area.spaces.active
                sp.overlay.show_overlays=False
                sp.shading.type='SOLID'
                sp.shading.light='FLAT'
                sp.shading.color_type='MATERIAL'
                sp.shading.background_type='VIEWPORT'
                sp.shading.background_color=(1,1,1)
                sp.region_3d.view_perspective='CAMERA'
                sp.region_3d.view_camera_zoom=4.
    print('mesh objects',len(names),'triangles after cap weld',total,'animated keys',moving,'keyframes',kf,flush=True)
    B.ops.wm.save_as_mainfile(filepath=str(here/'Piano.blend'),compress=True)
main()
