"""Disposable local camera and lights for the synthetic linked-collection round trip only."""
import bpy,sys,math
from mathutils import Vector
from pathlib import Path
home=Path(__file__).resolve().parent
base=home/'sample'
bpy.ops.wm.open_mainfile(filepath=str(base/'Overview.blend'),load_ui=False,use_scripts=False)
scene=bpy.context.scene
scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.denoising_use_gpu=False
scene.cycles.samples=2;scene.cycles.use_denoising=True;scene.cycles.max_bounces=2
scene.render.resolution_x=630;scene.render.resolution_y=418
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.view_settings.view_transform='Standard'
world=bpy.data.worlds.new('Inspection');world.use_nodes=True
scene.world=world
world.node_tree.nodes.get('Background').inputs[0].default_value=(.65,.72,.86,1)
world.node_tree.nodes.get('Background').inputs[1].default_value=.6
data=bpy.data.cameras.new('Temporary');data.type='ORTHO';data.clip_end=1200
cam=bpy.data.objects.new('Inspection',data)
scene.collection.objects.link(cam);scene.camera=cam
for name,power,location in [('Silk',400000,(-100,-160,220)),('Fill',140000,(120,-160,170)),('Back',330000,(80,100,195))]:
    d=bpy.data.lights.new(name,'AREA');d.size=165;d.energy=power
    ob=bpy.data.objects.new(name,d);scene.collection.objects.link(ob);ob.location=location
    ob.rotation_euler=(Vector((0,0,116))-ob.location).to_track_quat('-Z','Y').to_euler()
for f,point,angle,span in [(66,(0,-1,133),0,115),(318,(0,30,69),61,220),(945,(0,0,142),127,126),(1161,(0,0,123),-28,130),(1745,(0,0,94),-6,92)]:
    scene.frame_set(f)
    a=math.radians(angle)
    c=Vector(point);cam.location=c+Vector((math.sin(a)*400,-math.cos(a)*400,18))
    cam.rotation_euler=(c-cam.location).to_track_quat('-Z','Y').to_euler()
    data.ortho_scale=span
    scene.render.filepath=str(base/f'proof-{f}.png')
    bpy.ops.render.render(write_still=True)
