from pathlib import Path
import bpy
root=Path(__file__).resolve().parent
for j,scene in enumerate(sorted(bpy.data.scenes,key=lambda x:x.name)):
 bpy.context.window.scene=scene
 scene.frame_set(64);scene.render.resolution_percentage=50
 scene.render.filepath=str(root/('Scene-%d.png'%j))
 print(scene.name,scene.display.shading.light,scene.display.shading.color_type,scene.world.color[:])
 bpy.ops.render.render(write_still=True,scene=scene.name)
assert len(bpy.data.scenes)==2
assert len(bpy.data.actions)==2
