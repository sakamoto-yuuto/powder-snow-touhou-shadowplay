"""Read-only checks for Powder Snow Models 1.0.0. Run with Blender in background.

blender --background --factory-startup --disable-autoexec --python-exit-code 1 \
  --python verify.py -- /path/to/powder-snow-models-1.0.0
"""
# SPDX-License-Identifier: GPL-3.0-or-later
from pathlib import Path
import sys

import bpy
import numpy as np


# Label, stem, mesh objects, base mesh vertices, curves.
MODELS = [
    ("Y", "01-Yuki-Stage", 174, 704803, 0),
    ("R", "02-Rina-Stage", 148, 655249, 0),
    ("T", "03-Toya", 1, 109898, 0),
    ("S", "04-Yuki-Piano", 174, 704803, 0),
    ("W", "05-Rina-Hospital", 103, 590823, 0),
    ("G", "06-Yuki-Child", 148, 310717, 0),
    ("B", "07-Toya-Child", 149, 297705, 0),
    ("V18", "08-Yuki-Rina-V18", 255, 990773, 67),
    ("YB", "09-Yuki-Encore", 123, 248799, 18),
    ("RB", "10-Rina-Encore", 102, 290091, 16),
]


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def data_blocks():
    for prop in bpy.data.bl_rna.properties:
        if prop.type == 'COLLECTION':
            yield from getattr(bpy.data, prop.identifier)


def points(objects):
    """Get evaluated world coordinates, including armature deformation."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    arrays = []
    for obj in objects:
        ob = obj.evaluated_get(dg)
        xyz = np.empty((len(ob.data.vertices), 3), dtype=np.float32)
        ob.data.vertices.foreach_get('co', xyz.ravel())
        mat = np.asarray(ob.matrix_world, dtype=np.float32)
        arrays.append(xyz @ mat[:3, :3].T + mat[:3, 3])
    values = np.concatenate(arrays)
    require(np.isfinite(values).all(), 'Non-finite geometry')
    return values


def check_rig(label, meshes):
    arm = bpy.data.objects[label + '.Rig']
    require(len(arm.data.bones) == 58, 'Wrong bone count')
    for ob in meshes:
        require(ob.parent == arm and any(
            m.type == 'ARMATURE' and m.object == arm and m.show_viewport
            for m in ob.modifiers), 'Missing skin on ' + ob.name)
    if label == 'S':
        require(len(bpy.data.shape_keys) == 7, 'Missing dress shapes')
        for key in bpy.data.shape_keys:
            require(key.key_blocks['Piano • Seat'].value > 0.99, 'Seat disabled')
    # Rotate each joint separately in memory. No keyframes or file writes.
    rest = points(meshes)
    for name in ('head', 'hand.L'):
        bone = arm.pose.bones[name]
        initial = bone.matrix_basis.copy()
        bone.rotation_mode = 'XYZ'
        bone.rotation_euler.x += 0.12
        moved = points(meshes)
        require(np.max(np.abs(moved - rest)) > 0.01, label + ' ' + name + ' had no effect')
        bone.matrix_basis = initial
        require(np.max(np.abs(points(meshes) - rest)) < 0.001, 'Pose reset failed')


def check_portrait(label, scene):
    prefix = label[0] + '.'
    require({(m.frame, m.camera.name[:2]) for m in scene.timeline_markers if m.camera} ==
            {(1 + i * 60, f'{i + 1:02d}') for i in range(5)}, 'Missing camera marker')
    for suffix, count in [('Orchestra', 20), ('Fingers.L', 20), ('Fingers.R', 20)]:
        require(len(bpy.data.objects[prefix + suffix].data.bones) == count, suffix)
    drivers = [f for block in data_blocks() if (ad := getattr(block, 'animation_data', None))
               for f in ad.drivers]
    require(len(drivers) == {'YB': 318, 'RB': 306}[label], 'Missing drivers')
    for f in drivers:
        d = f.driver
        require(d.is_valid and f.is_valid and
                (d.type == 'AVERAGE' or (d.type == 'SCRIPTED' and d.is_simple_expression)),
                'Unexpected driver ' + f.data_path)
    for control, prop, mesh in [('Gaze', 'Blink', 'Gaze.L.Fold'), ('Voice', 'Open', 'Face.Oval')]:
        obj = bpy.data.objects[prefix + control]
        target = bpy.data.objects[prefix + mesh]
        old = obj[prop]
        samples = []
        for value in (0.0, 1.0):
            obj[prop] = value
            obj.update_tag()
            samples.append(points([target]))
        require(np.max(np.abs(samples[1] - samples[0])) > 0.0001, 'Inactive ' + prop)
        obj[prop] = old
        obj.update_tag()


def verify(folder):
    for label, stem, count, vertices, curves in MODELS:
        path = folder / (stem + '.blend')
        require(path.is_file() and path.resolve().parent == folder, 'Missing ' + path.name)
        bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
        scene = bpy.context.scene
        scene.frame_set(1)
        bpy.context.view_layer.update()
        require(len(bpy.data.scenes) == 1 and not list(bpy.utils.blend_paths()), 'External path')
        for attr in ('libraries', 'images', 'movieclips', 'sounds', 'actions', 'texts',
                     'fonts', 'cache_files', 'volumes'):
            require(not len(getattr(bpy.data, attr)), 'Unexpected ' + attr)
        require(not scene.sequence_editor or not scene.sequence_editor.strips, 'Unexpected strips')
        meshes = [o for o in scene.objects if o.type == 'MESH']
        require(len(meshes) == count and sum(len(o.data.vertices) for o in meshes) == vertices,
                'Mesh counts changed in ' + stem)
        require(sum(o.type == 'CURVE' for o in scene.objects) == curves, 'Curve count changed')
        require(all(o.visible_get() for o in meshes), 'Hidden mesh in ' + stem)
        if len(label) == 1:
            check_rig(label, meshes)
        elif label == 'V18':
            require(not len(bpy.data.armatures) and len(bpy.data.lights) == 5, 'Studio changed')
            points(meshes)
        else:
            check_portrait(label, scene)
        print(f'PASS  {stem}   {count} meshes, {vertices:,} vertices', flush=True)
    print(f'PASS  {len(MODELS)} Blender files. No files written.', flush=True)


if __name__ == '__main__':
    require(bpy.app.background, 'Run in a separate Blender background process')
    require('--' in sys.argv and len(sys.argv) == sys.argv.index('--') + 2,
            'Pass -- followed by the extracted models directory')
    verify(Path(sys.argv[-1]).expanduser().resolve(strict=True))
