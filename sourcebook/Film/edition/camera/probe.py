"""Single asymmetric target verifies Blender's projection convention and native X mirror."""
import bpy
import os
import numpy as np
from pathlib import Path

D = Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = 2
sc.cycles.use_denoising = False
sc.render.film_transparent = True
sc.render.resolution_x, sc.render.resolution_y = 320, 180
sc.render.resolution_percentage = 100
sc.render.image_settings.color_mode = 'RGBA'
sc.render.image_settings.file_format = 'PNG'
cam = bpy.data.objects.new('Camera', bpy.data.cameras.new('Camera'))
sc.collection.objects.link(cam)
sc.camera = cam
bpy.ops.mesh.primitive_plane_add(size=.5, location=(1., .4, -10.))
cam.data.lens = 36.
cam.data.shift_x = .04
cam.data.shift_y = -.03
print("Blender",bpy.app.version_string,"pid",os.getpid(),"mm hardmax",cam.data.bl_rna.properties["lens"].hard_max)
for sign in [1,-1]:
    cam.scale.x = sign
    bpy.context.view_layer.update()
    m = cam.calc_matrix_camera(bpy.context.evaluated_depsgraph_get(), x=320, y=180)
    mv = m @ cam.matrix_world.normalized().inverted()
    point = np.asarray(mv) @ [1,.4,-10,1]
    px = (point[:2] / point[3] + 1) * [160,90]
    sc.render.filepath = str(D / f"target{sign}.png")
    bpy.ops.render.render(write_still=True)
    a = bpy.data.images.load(sc.render.filepath, check_existing=False)
    w = np.asarray(a.pixels[:]).reshape(180,320,4)[:,:,3]
    y,x = np.indices(w.shape)
    actual = np.array([(x*w).sum(),(y*w).sum()]) / w.sum() + .5
    print("MIRROR",sign,"expected_image_xy",px,"actual_image_xy",actual)
    bpy.data.images.remove(a)
    assert np.max(np.abs(actual-px)) < .4
