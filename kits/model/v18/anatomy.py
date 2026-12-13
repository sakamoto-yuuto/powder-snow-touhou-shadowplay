"""Small anatomical forms on the continuous torso. Author in pattern space (cm).
The colour layer is a warm wash in the recesses, on top of real relief.
It can be disconnected from the BSDF for an unpainted clay inspection.
"""
import bpy
import numpy as np
from kit import scol, mat


def soft(x):
    t = np.clip(x, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def g(x, w):
    return np.exp(-((x / w) ** 2))


def carve(ob, glove):
    # Use the existing Catmull-Clark surface as the denser working cage.
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    baked = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), depsgraph=dg)
    original = ob.data
    ob.modifiers.clear()
    ob.data = baked
    if not original.users:
        bpy.data.meshes.remove(original)
    raw = np.empty((len(baked.vertices), 3), np.float32)
    baked.vertices.foreach_get("co", raw.ravel())
    x, y, z = raw.T
    u = np.abs(x)
    anterior = soft((-y - 1.6) / 2.4)
    posterior = soft((y - 1.35) / 2.7)
    # The clavicle is low and round at the sternal end, flatter at the
    # acromial end. The upper hollow sits behind its lit anterior lip.
    crest = 127.15 + 1.02 * soft((u - 0.48) / 2.62) + 0.27 * soft((u - 7.2) / 4.6)
    crest += 0.12 * g(u - 3.5, 2.7)
    d = z - crest
    length = soft((u - 0.48) / 1.1) * soft((13.13 - u) / 4.5)
    inner = g(u - 2.15, 1.51)
    upper = g(d - 0.59, 0.48)
    valley = g(x, 1.28) * g(z - 127.75, 0.97)
    scm = g(u - 1.64 - 0.31 * (z - 129), 0.68) * g(z - 131.85, 3.48)
    relief = (
        length * ((0.345 + 0.065 * inner) * g(d, 0.435) - 0.176 * upper)
        - 0.42 * valley
        + 0.127 * scm
    )
    wash = (
        length * ((0.227 + 0.173 * inner) * g(d - 0.5, 0.22) + 0.056 * upper - 0.076 * g(d, 0.33))
        + 0.14 * valley
    )
    wash += 0.046 * scm
    if glove:
        # Pair the planes down to the asymmetric V where the lapels cross.
        cen = 0.17 - 0.228 * (z - 121.0) - 0.12 * g(z - 123.35, 1.06)
        envelope = soft((z - 118.4) / 1.48) * soft((124.64 - z) / 2.7)
        line = g(x - cen, 0.314 + 0.070 * abs(z - 121.58)) * envelope
        plane = g(u - 3.88, 2.70) * g(z - 121.46, 2.8)
        relief += 0.32 * plane - 0.572 * line
        wash += 0.46 * line + 0.06 * g(x - cen, 1.04) * envelope - 0.029 * plane
        wash += 0.179 * g(x - 0.29 * (z - 122.0), 0.245) * g(z - 123.25, 1.20)
    # Scapular lower angles turn into the broad latissimus plane. The
    # medial borders taper away above the inferior scapular angles.
    channel = g(z - 116.8, 10.9) * soft((131.0 - z) / 5.8)
    groove = g(x, 0.538) * channel
    cords = g(u - 1.57, 1.20) * channel
    blade = g(u - 6.49 - 0.24 * (z - 120), 2.53) * g(z - 120.6, 5.45)
    lat = g(u - 8.57 - 0.33 * (z - 116.1), 2.15) * g(z - 116.7, 5.86)
    a = 4.79 - 0.506 * (z - 117.4) + 0.077 * (z - 117.4) ** 2
    seam = g(u - a, 0.58) * g(z - 117.17, 3.04)
    back = 0.434 * blade + 0.245 * lat - 0.33 * seam - 0.48 * groove + 0.102 * cords
    back -= 0.22 * g(x, 1.51) * channel
    rear = (
        0.34 * g(x, 0.32) * channel + 0.076 * groove + 0.351 * seam - 0.032 * blade - 0.026 * cords
    )
    rear += 0.05 * g(u - 8.2, 1.94) * g(z - 113.5, 2.41)
    y += posterior * back - anterior * relief
    baked.vertices.foreach_set("co", raw.ravel())
    baked.update()
    # The base matches the head exactly. Tint fades on the neck and arms.
    shadow = np.clip(anterior * wash + posterior * rear, -0.125, 0.86)
    shade = np.array(scol("#FFE2D6")[:3])
    shade2 = np.array(scol("#8D4F4B")[:3])
    rgba = np.ones((len(x), 4), np.float32)
    rgba[:, :3] = shade + (shade2 - shade) * shadow[:, None]
    rgba[:, :3] = np.clip(rgba[:, :3], 0.0, 1.0)
    layer = baked.color_attributes.new(name="Watercolour", type="FLOAT_COLOR", domain="POINT")
    layer.data.foreach_set("color", rgba.ravel())
    paint = mat(("B" if glove else "A") + " | porcelain · collarbone", "#FFE2D6", 0.50)
    nt = paint.node_tree
    v = nt.nodes.new("ShaderNodeVertexColor")
    v.layer_name = layer.name
    v.name = v.label = "Warm recess wash"
    v.location = (-420, 350)
    nt.links.new(v.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    ob.data.materials[0] = paint
    print("Carved upper body", ob.name, len(baked.vertices), len(baked.polygons), flush=True)
