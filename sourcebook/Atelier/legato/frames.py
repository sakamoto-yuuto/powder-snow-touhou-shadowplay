"""Check real keyframe evaluation and render the microphone pose on CPU."""
import bpy,os,json
import numpy as np
from math import radians,sin,cos
from mathutils import Vector
from . import settle,attach
from .probe import coords,HERE


def camera(scene):
    from tsumugi.proof import shading
    scene.render.engine='CYCLES'
    scene.cycles.device='CPU'
    scene.render.threads_mode='FIXED'
    scene.render.threads=2
    scene.cycles.samples=2
    scene.cycles.use_denoising=False
    scene.cycles.use_adaptive_sampling=False
    scene.cycles.max_bounces=0
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGB'
    scene.view_settings.view_transform='Standard'
    scene.world=bpy.data.worlds.new('Proof')
    scene.world.node_tree.nodes.get('Background').inputs[0].default_value=(.866,.881,.936,1.)
    cam=bpy.data.objects.new('Moving hair proof',bpy.data.cameras.new('Plate'))
    scene.collection.objects.link(cam)
    cam.data.type='ORTHO'
    cam.data.clip_end=300.
    scene.camera=cam
    scene.render.resolution_percentage=100
    scene.render.resolution_x=438
    scene.render.resolution_y=600
    shading(False)
    return cam


def timeline(rig,ctrl,o,folder,render=False):
    scene=bpy.context.scene
    o.pose(rig,.5)
    folder.mkdir(exist_ok=True)
    starts={1:(-1.,.23),7:(0.,0.),13:(1.,.23),19:(0.,1.),25:(0.,0.)}
    for frame,(side,back) in starts.items():
        settle(ctrl,side,back)
        for key in ('side','back'):
            ctrl.keyframe_insert(data_path='["'+key+'"]',frame=frame,group='Legato')
    checks=[]
    for frame in range(1,26):
        scene.frame_set(frame)
        dg=bpy.context.evaluated_depsgraph_get()
        r=o.inspect({q.name:coords(q,dg) for q in o.hair},frame in (1,13,19))
        if frame in starts:
            s,b=starts[frame]
            assert abs(ctrl['side']-s)<.0001 and abs(ctrl['back']-b)<.0001
        r.update(frame=frame,side=ctrl['side'],back=ctrl['back'])
        assert abs(r['travel'][0]-2.83*ctrl['side'])<.02
        assert not (r['hits'] or r['folds'] or r['loose']),r
        checks.append(r)
    (folder/'keys.json').write_text(json.dumps(checks,indent=1),encoding='utf8')
    print('FRAMES',len(checks),'min bow sample',min(q['min_bow'] for q in checks),flush=True)
    if not render:return
    cam=camera(scene)
    for frame,yaw in [(1,180),(7,180),(13,180),(7,90),(19,90),(13,136),(1,0)]:
        scene.frame_set(frame)
        theta=radians(yaw)
        axis=Vector((sin(theta),-cos(theta),0))
        centre=Vector((0,.33,131.12))
        cam.location=centre+axis*113.
        cam.rotation_euler=(-axis).to_track_quat('-Z','Y').to_euler()
        cam.data.ortho_scale=71.
        scene.render.filepath=str(folder/('key-%02d-%03d.png'%(frame,yaw)))
        bpy.ops.render.render(write_still=True)
