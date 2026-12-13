"""Static ordered quad cage, before cloth fairing and skinning."""
import bpy
import numpy as np
import portrait, tailoring, limbs
from flow import parts

palette = {
    "Jacket": "394155",
    "Blue": "CDA869",
    "Deep": "647a85",
    "Trim": "838D9B",
    "White": "eeeae1",
    "Silver": "d0cec5",
    "Piping": "60676c",
    "Skin": "D7AA83",
    "Warm": "bd9077",
    "Mouth": "885c4a",
    "Iris": "525767",
    "Ink": "251e1b",
    "Hair": "394155",
    "Dark": "272524",
    "Shine": "453d38",
    "Sole": "dfd9c8",
    "Shoe": "686564",
    "Trouser": "3c3b3d",
    "Slate": "4d4a4a",
}


def mat(name):
    color = palette[name]
    rgba = tuple((int(color[i : i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)) + (1.0,)
    m = bpy.data.materials.new("C • " + name)
    m.diffuse_color = rgba
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = rgba
    p.inputs["Roughness"].default_value = 0.69
    p.inputs["Specular IOR Level"].default_value = 0.14
    return m


def build():
    if not bpy.app.background or bpy.data.filepath:
        raise RuntimeError("Use build.py in a fresh background process")
    parts.clear()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 0.01
    scene.name = "POWDER SNOW  •  Study C"
    col = bpy.data.collections.new("03   /   Study C")
    scene.collection.children.link(col)
    root = bpy.data.objects.new("Study C", None)
    col.objects.link(root)
    portrait.face()
    portrait.hair()
    tailoring.cloth()
    tailoring.sleeves()
    limbs.legs()
    limbs.hands()
    parts.sort(key=lambda p: p.region)
    names = []
    groups = {}
    vbound = [0]
    V = []
    F = []
    matids = []
    for piece in parts:
        assert piece.name not in names, piece.name
        V.append(piece.p)
        F.append(piece.f + vbound[-1])
        matids.extend([list(palette).index(piece.color)] * len(piece.f))
        names.append(piece.name)
        for group, idx in piece.groups.items():
            assert group not in groups, group
            groups[group] = idx + vbound[-1]
        g = "RG_" + ["", "face", "upper", "hair", "jacket", "hands", "legs"][piece.region]
        groups.setdefault(g, []).extend(range(vbound[-1], vbound[-1] + len(piece.p)))
        vbound.append(vbound[-1] + len(piece.p))
    V = np.vstack(V).astype("f4")
    F = np.vstack(F)
    # Protect reproducible contact and anatomical landmarks for local sliding.
    for tag, idx in list(groups.items()):
        if tag.startswith("ARC_"):
            groups["FEATURE_" + tag[4:]] = idx
    groups["LOCK"] = np.unique(
        np.r_[
            np.where((V[:, 2] < 0.26) | (V[:, 2] > 175.7))[0],
            groups["ARC_profile"],
            groups["LOOP_throat"],
            groups["LOOP_cuff.L"],
            groups["LOOP_cuff.R"],
        ]
    )
    mesh = bpy.data.meshes.new("C • Ordered quad cage")
    mesh.from_pydata(V.tolist(), [], F.tolist())
    ob = bpy.data.objects.new("RETOPO", mesh)
    col.objects.link(ob)
    ob.parent = root
    for name in palette:
        mesh.materials.append(mat(name))
    mesh.polygons.foreach_set("material_index", np.array(matids, "i4"))
    mesh.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    mesh.update()
    mesh.calc_loop_triangles()
    for n, idx in groups.items():
        g = ob.vertex_groups.new(name=n)
        g.add(list(map(int, idx)), 1.0, "REPLACE")
    bpy.context.view_layer.update()
    return ob, len(parts)
