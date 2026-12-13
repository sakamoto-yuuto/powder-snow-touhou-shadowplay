"""Blender background check. Creates only static components in memory."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

import bpy
import numpy as np
from mathutils import Quaternion
import atelierkit
import fingers
import gaze
import orchestra
import portrait
import solo


def section(name, make):
    before = set(bpy.context.scene.objects)
    result = make()
    added = [ob for ob in bpy.context.scene.objects if ob not in before]
    for ob in added:
        ob['section'] = name
    return result, added


def coords(ob):
    evaluated = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    xyz = np.empty((len(evaluated.data.vertices), 3), dtype='f4')
    evaluated.data.vertices.foreach_get('co', xyz.ravel())
    assert np.isfinite(xyz).all()
    return xyz


def check(role):
    hands, objects = section('fingers', lambda: fingers.build(role))
    face, parts = section('portrait', lambda: portrait.face(role))
    eyes, lids = section('gaze', lambda: gaze.build(role))
    # A simple ellipsoid crosses the elbow and samples the original upper-arm field.
    probe = atelierkit.oval(role+'.Yoke', (19, 1, 103), (2, 2, 9), None)
    probe['section'] = 'portamento'
    objects += parts + lids + [probe]
    body = orchestra.attach(role, objects)
    mic = solo.equip(role, objects, body)
    assert mic[0].parent in hands
    assert all(hand.parent == body and hand.parent_type == 'BONE' for hand in hands)
    assert probe.modifiers[0].use_deform_preserve_volume
    assert len(probe.vertex_groups) >= 2
    for ob in [probe] + [ob for ob in objects if ob.get('part') == 'hand']:
        for v in ob.data.vertices:
            assert abs(sum(g.weight for g in v.groups) - 1) < 2e-6
    arm_rest = coords(probe)
    face_rest = coords(face)
    lid = next(ob for ob in lids if ob.name.endswith('.L.Rim'))
    lid_rest = coords(lid)
    voice = bpy.data.objects[role+'.Voice']
    voice.update_tag()
    for name, value in dict(Open=.6, Round=.25, Smile=.2, Profile=.3).items():
        voice[name] = value
    voice.update_tag()
    eyes['Blink'], eyes['AimX'], eyes['AimZ'] = .65, .3, -.2
    eyes.update_tag()
    orchestra.rotate(body, 'forearm.L', Quaternion((1, 0, 0), -.55))
    bpy.context.view_layer.update()
    for ob, rest in [(probe, arm_rest), (face, face_rest), (lid, lid_rest)]:
        assert np.max(abs(coords(ob)-rest)) > .01, ob.name
    keys = face.data.shape_keys.key_blocks
    np.testing.assert_allclose([keys[name].value for name in ('A', 'U', 'Smile')],
                               [.45, .15, .08], atol=1e-6)
    blocks = [ob.data.shape_keys for ob in objects if ob.type == 'MESH' and ob.data.shape_keys]
    drivers = [fc.driver for block in blocks for fc in block.animation_data.drivers]
    assert drivers and all(d.is_valid and d.is_simple_expression for d in drivers)
    bones = sum(len(rig.data.bones) for rig in (body, *hands))
    assert bones == 60
    print(f'PASS {role} | {bones} bones | {len(drivers)} drivers | {len(mic)-1} microphone meshes')


if __name__ == '__main__':
    if not bpy.app.background or bpy.data.filepath or not __debug__:
        raise RuntimeError('Use a fresh background Blender process with assertions enabled.')
    for preset in ('Y', 'R'):
        check(preset)
    assert not bpy.data.actions
    print('PASS | static rig and expression checks')
