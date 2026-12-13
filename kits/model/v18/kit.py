import bpy, math
from mathutils import Vector


def scol(c):
    if isinstance(c, str):
        c = c.lstrip("#")
        if len(c) == 3:
            c = "".join(v * 2 for v in c)
        c = [int(c[i : i + 2], 16) / 255 for i in (0, 2, 4)]
        c = [v / 12.92 if v < 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
    return (*c[:3], 1.0)


def mat(name, hex, rough=0.5, metal=0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    c = scol(hex)
    m = bpy.data.materials.new(name)
    m.diffuse_color = c
    m.roughness = rough
    m.metallic = metal
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = c
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if metal == 0:
        b.inputs["Specular IOR Level"].default_value = 0.24
    return m


def link(name, dat, m):
    ob = bpy.data.objects.new(name, dat)
    bpy.context.collection.objects.link(ob)
    if m:
        dat.materials.append(m)
    return ob


def mesh(name, verts, faces, material, sub=0, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    ob = link(name, me, material)
    if sub:
        mo = ob.modifiers.new("Polish", "SUBSURF")
        mo.levels = mo.render_levels = int(sub)
    return ob


def ell(name, loc, scale, material, seg=32, rings=20):
    from math import sin, cos, pi

    v = [(0, 0, -1)]
    f = []
    for j in range(1, rings):
        a = pi * j / rings
        v.extend(
            (sin(a) * cos(t * 2 * pi / seg), sin(a) * sin(t * 2 * pi / seg), -cos(a))
            for t in range(seg)
        )
        for i in range(seg):
            a1 = (j - 1) * seg + i + 1
            a2 = (j - 1) * seg + (i + 1) % seg + 1
            if j == 1:
                f.append((0, a2, a1))
            else:
                f.append((a1 - seg, a2 - seg, a2, a1))
            if j == rings - 1:
                f.append((a1, a2, (j * seg + 1)))
    v.append((0, 0, 1))
    o = mesh(name, v, f, material)
    o.location = loc
    o.scale = scale
    return o


def cord(name, pts, radius, material, radii=None):
    cv = bpy.data.curves.new(name, "CURVE")
    cv.dimensions = "3D"
    cv.resolution_u = 8
    cv.bevel_depth = radius
    cv.bevel_resolution = 3
    cv.use_fill_caps = True
    s = cv.splines.new("BEZIER")
    s.bezier_points.add(len(pts) - 1)
    for i, (b, p) in enumerate(zip(s.bezier_points, pts)):
        b.co = p
        b.handle_left_type = b.handle_right_type = "AUTO"
        if radii is not None:
            b.radius = radii[i]
    return link(name, cv, material)
