"""Static V18 studio. Called by the background-only entry point."""
import bpy
import stage as s
from kit import scol
from math import radians, sin


def grad():
    # A pearl-white cyclorama visible to the camera only. Lights are independent of this plate.
    tree = s.scene.world.node_tree
    flat = [n for n in tree.nodes if n.type == "BACKGROUND" and n != tree.nodes.get("Background")][
        0
    ]
    tex = tree.nodes.new("ShaderNodeTexCoord")
    tex.location = (-1100, -400)
    sep = tree.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-850, -400)
    ramp = tree.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-610, -470)
    a, b = ramp.color_ramp.elements
    a.color = scol("#DEE2EF")
    b.color = scol("#F8F9FF")
    tree.links.new(tex.outputs["Window"], sep.inputs[0])
    tree.links.new(sep.outputs["Y"], ramp.inputs["Fac"])
    hue = tree.nodes.new("ShaderNodeValToRGB")
    hue.location = (-610, -210)
    a, b = hue.color_ramp.elements
    a.color = scol("#FFF1F4")
    b.color = scol("#DDEDFC")
    tree.links.new(sep.outputs["X"], hue.inputs["Fac"])
    mix = tree.nodes.new("ShaderNodeMixRGB")
    mix.location = (-260, -360)
    mix.inputs[0].default_value = 0.35
    tree.links.new(ramp.outputs[0], mix.inputs[1])
    tree.links.new(hue.outputs[0], mix.inputs[2])
    tree.links.new(mix.outputs[0], flat.inputs[0])
    flat.inputs[1].default_value = 1.134


def init():
    global a, b, sc
    s.setup()
    sc = s.scene
    a = s.model("A")
    b = s.model("B")
    grad()
    sc.cycles.adaptive_threshold = 0.029
    for o in s.room.objects:
        o.hide_set(True)
    for m in bpy.data.materials:
        if m.node_tree is None:
            continue
        p = m.node_tree.nodes.get("Principled BSDF")
        if not p:
            continue
        if any(
            x in m.name
            for x in (
                "Ribbon",
                "Organza",
                "Grosgrain",
                "Satin",
                "Glove",
                "Rolled silk",
                "Silk underlayer",
                "A Silk",
                "B Silk",
            )
        ):
            p.inputs["Sheen Weight"].default_value = 0.146
            p.inputs["Sheen Roughness"].default_value = 0.47
        if "Skin" == m.name or "porcelain" in m.name:
            p.inputs["Specular IOR Level"].default_value = 0.166
        if "Crown" in m.name or " · Silk" in m.name or " · Mids" in m.name or " · Glint" in m.name:
            p.inputs["Coat Weight"].default_value = 0.112
            p.inputs["Coat Roughness"].default_value = 0.384
    a["role"] = "Study A"
    b["role"] = "Study B"
    for o in [a, b]:
        o[
            "collection_guide"
        ] = "01 face   02 shoulders   03 coiffure   04 dress   05 hands   06 legs"
        o["study"] = "Static mannequin study"
        o["unit"] = "centimetre"


def spin(angles, sep, head, slip=0):
    for i, (root, turn) in enumerate(zip([a, b], angles)):
        x = -sep if not i else sep
        angle = radians(turn)
        root.rotation_euler.z = angle
        root.location.x = x + ((3.7 if i else 1.23) * sin(angle) if head else 0)
        root.location.y = slip * i
        root.location.z = 0
        root.scale = ((1 if i == 0 or head else 1.028),) * 3


def orbit(kind, i):
    head = kind == "face"
    spin([15 * i] * 2, 17.52 if head else 38.1, head)
    if head:
        s.shot((0, 0, 147.25), 0, 69, (1600, 1000))
    else:
        s.shot((0, 0, 84.25), 0, 182, (1500, 1600))


def anchor():
    spin((0, 0), 38.1, False)
    s.shot((0, 0, 84.25), 0, 182, (2250, 2400))
    sc.cycles.samples = 28
