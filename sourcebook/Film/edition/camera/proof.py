"""CPU-only stills from the saved native cuts. Temporary lighting remains in memory."""
import sys
from pathlib import Path
import bpy
from mathutils import Vector

sys.dont_write_bytecode=True
D = Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from director import load, sha, note

source = D/'Director.blend'
meta = load(D/'Director.json')
assert sha(source) == meta['sha256']
bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=True, use_scripts=False)
sc = bpy.context.scene
assert sc.frame_current == meta['opening'] and sc.camera.name == 'Y • Perspective'
views = [a.spaces.active for a in bpy.context.screen.areas if a.type=='VIEW_3D']
assert views and all(v.region_3d.view_perspective=='CAMERA' and not v.use_local_camera for v in views)
note(f'重开已保存布局，默认帧 {sc.frame_current}、{sc.camera.name}，摄像机视图和联动均已启用。下一步临时 CPU 出图，检查实际构图。')
sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.denoising_use_gpu = False
sc.cycles.use_denoising = True
sc.cycles.samples = 3
sc.cycles.max_bounces = 2
sc.render.resolution_x,sc.render.resolution_y = 640,360
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'PNG'
sc.view_settings.view_transform = 'Standard'
world = bpy.data.worlds.new('Proof lights')
sc.world = world
if not world.node_tree:
    world.use_nodes = True
bg = world.node_tree.nodes['Background']
bg.inputs[0].default_value = (.47,.58,.75,1.)
bg.inputs[1].default_value = .75
for i,(direction, power, color) in enumerate([((1.,.6,-.7),1.65,(1.,.9,.78)), ((-.4,1.,-.25),.89,(.92,.98,1.)), ((0.,-1.,-.2),1.9,(.92,.94,1.))]):
    lamp = bpy.data.lights.new(f'Proof {i}','SUN')
    lamp.energy = power
    lamp.color = color
    lamp.angle = .28
    ob = bpy.data.objects.new(lamp.name,lamp)
    sc.collection.objects.link(ob)
    ob.rotation_euler = Vector(direction).to_track_quat('-Z','Y').to_euler()

for frame in [meta['opening'],3484,26049,4245,1625,2140,3681,3880,4370]:
    sc.frame_set(frame)
    assert all(v.camera == sc.camera for v in views), (frame,sc.camera,[v.camera for v in views])
    sc.render.filepath = str(D/f'proof-{frame}.png')
    bpy.ops.render.render(write_still=True)
    note(f'实拍机位 {frame} {sc.camera.name}，CPU 640×360 {sc.render.filepath}。下一步核对图像和镜头表。')
assert sha(source) == meta['sha256']
