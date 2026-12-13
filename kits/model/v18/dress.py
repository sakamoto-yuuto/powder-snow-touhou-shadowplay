"""POWDER SNOW | sewn stage costumes. All coordinates are in centimetres."""
from math import sin, cos, pi, exp, sqrt
from mathutils import Vector
from kit import mat, mesh, cord
from body import torso

TAU = 2 * pi


def mix(a, b, t):
    return a + (b - a) * t


def sat(t):
    return max(0, min(1, t))


def smooth(t):
    t = sat(t)
    return t * t * (3 - 2 * t)


def line(nodes, x):
    for (u, a), (v, b) in zip(nodes, nodes[1:]):
        if x <= v:
            return mix(a, b, sat((x - u) / (v - u)))
    return nodes[-1][1]


def cloth(name, n, rows, fn, m, th=0.18, reverse=False, loop=True, sub=0, radial=None, cap=False):
    """Sewn shell, rows run hem to shoulder, columns around each pattern."""
    count = n if loop else n + 1
    verts = [fn(i / n, t) for t in rows for i in range(count)]
    faces = []
    for j in range(len(rows) - 1):
        for i in range(n):
            a = j * count + i
            b = j * count + ((i + 1) % count)
            f = (a, b, b + count, a + count)
            faces.append(f[::-1] if reverse else f)
    if cap:
        last = tuple(range(len(verts) - count, len(verts)))
        faces.append(last[::-1] if reverse else last)
    if radial is not None:
        # Tight notches are backed in pattern space, keeping the inside return
        # from pinching through a dart when its radius is less than the welt.
        k = len(verts)
        for j in range(k):
            a = radial((j % count) / n)
            x, y, z = verts[j]
            verts.append((x - th * sin(a), y + th * cos(a), z))
        faces.extend(tuple(i + k for i in reversed(f)) for f in faces[:])
        for i in range(n):
            l = (i + 1) % count
            b = k - count
            for p, q in [(l, i), (b + i, b + l)]:
                f = (p, q, q + k, p + k)
                faces.append(f[::-1] if reverse else f)
        th = 0
    ob = mesh(name, verts, faces, m, sub=sub)
    if th:
        so = ob.modifiers.new("Fabric thickness", "SOLIDIFY")
        so.thickness = th
        so.offset = -1
        so.use_quality_normals = True
    return ob


def steps(n):
    return [i / n for i in range(n + 1)]


def piping(name, func, m, r=0.09, n=64):
    ob = cord(name, [func(i / n) for i in range(n)], r, m)
    ob.data.splines[0].use_cyclic_u = True
    ob.data.resolution_u = 2
    ob.data.bevel_resolution = 1
    return ob


def braid(name, fn, m, r):
    pts = [Vector(fn(t)) for t in steps(50)]
    rings = []
    faces = []
    n = 10
    for j, p in enumerate(pts):
        tangent = (pts[min(j + 1, 50)] - pts[max(j - 1, 0)]).normalized()
        e = tangent.cross(Vector((0, 1, 0))).normalized()
        h = tangent.cross(e)
        for i in range(n):
            a = TAU * i / n
            rings.append(tuple(p + r * (e * cos(a) + h * sin(a))))
            if j:
                a = (j - 1) * n + i
                b = (j - 1) * n + (i + 1) % n
                faces.append((a, b, b + n, a + n))
    faces.append(tuple(reversed(range(n))))
    faces.append(tuple(range(len(rings) - n, len(rings))))
    return mesh(name, rings, faces, m)


def fit(a, z, d=0.42):
    x, y, z = torso(a, z)
    return x + d * sin(a), y - d * cos(a), z


def tailoring(a, z, soft_darts):
    """Small tension folds run from the side seam towards the waist darts."""
    q = abs((a + pi) % TAU - pi)
    sign = 1 if sin(a) > 0 else -1

    def g(v, width):
        return exp(-((v / width) ** 2))

    def roll(v, width):
        return g(v, width) - 0.59 * g(v + width * 1.13, width * 0.85)

    # Upper panels pass over a rounded rib cage and turn in under the bust.
    turn = 112.73 + 4.2 * (q - 0.475) ** 2 + 0.09 * sign
    gather = g(q - 0.85, 0.38) * roll(z - turn, 0.81)
    side = 110.6 + 2.38 * (q - 0.84) + 0.29 * sign
    dart = g(q - 1.04, 0.47) * roll(z - side, 0.61)
    lower = (104.4 if soft_darts else 107.6) + 1.14 * (q - 1.26) + 0.36 * sign
    pull = g(q - 1.31, 0.54) * roll(z - lower, 0.55)
    crease = q - (0.69 + 0.023 * (z - 108) + 0.022 * sign)
    princess = g(z - 108.35, 4.1) * roll(crease, 0.086)
    cross = g(q - 2.04, 0.36) * roll(z - 105.45 + 2.23 * (q - 2.11), 0.7)
    return 0.164 * gather + 0.124 * dart + 0.105 * pull + 0.096 * princess + 0.11 * cross


def surface(m, kind):
    """Small-scale fibre relief in object coordinates. No external textures."""
    tree = m.node_tree
    b = tree.nodes.get("Principled BSDF")
    if not b or tree.nodes.get("Woven filament"):
        return
    ribbon = kind == 4
    organza = kind == 5
    b.inputs["Specular IOR Level"].default_value = 0.34 if ribbon else 0.29
    b.inputs["Anisotropic"].default_value = 0.29 if ribbon else 0.16
    b.inputs["Coat Weight"].default_value = 0.105 if ribbon else 0.046
    b.inputs["Coat Roughness"].default_value = 0.33 if ribbon else 0.41
    b.inputs["Sheen Weight"].default_value = 0.145
    b.inputs["Sheen Roughness"].default_value = 0.47

    def node(t, n, x, y):
        obj = tree.nodes.new(t)
        obj.name = obj.label = n
        obj.location = (x, y)
        return obj

    coord = node("ShaderNodeTexCoord", "Pattern space", -1160, -170)
    scale = node("ShaderNodeVectorMath", "Silk grain direction", -939, -170)
    scale.operation = "MULTIPLY"
    scale.inputs[1].default_value = (1.0, 1.0, 3.8 if ribbon else 2.15)
    noise = node("ShaderNodeTexNoise", "Woven filament", -710, -170)
    noise.inputs["Scale"].default_value = 7.4
    noise.inputs["Detail"].default_value = 1.45
    noise.inputs["Roughness"].default_value = 0.43
    rough = node("ShaderNodeMapRange", "Satin lustre", -407, 120)
    centre = 0.321 if ribbon else (0.49 if organza else 0.39)
    rough.inputs["To Min"].default_value = centre - 0.115
    rough.inputs["To Max"].default_value = centre + 0.115
    bump = node("ShaderNodeBump", "Micro relief", -410, -298)
    bump.inputs["Strength"].default_value = 0.096 if organza else 0.064
    bump.inputs["Distance"].default_value = 0.026
    link = tree.links.new
    link(coord.outputs["Object"], scale.inputs[0])
    link(scale.outputs[0], noise.inputs["Vector"])
    link(noise.outputs["Fac"], rough.inputs["Value"])
    link(rough.outputs[0], b.inputs["Roughness"])
    link(noise.outputs["Fac"], bump.inputs["Height"])
    link(bump.outputs["Normal"], b.inputs["Normal"])


from styles import STYLES


def build(role):
    """Sleeveless round-neck shell and a single flared panel."""
    style = STYLES[role]
    base = mat(role + " Silk", style.cloth, 0.5)
    edge = mat(role + " Trim", style.trim, 0.48)
    surface(base, 0)

    def bodice(u, t):
        a = u * TAU
        z = mix(99.0, 126.0 - 2.6 * cos(a), t)
        d = 0.62 + 0.67 * exp(-(((z - 118) / 4.2) ** 2)) * max(0, cos(a)) ** 22
        d += 0.84 * smooth((z - 117) / 5) * smooth((abs(sin(a)) - 0.65) / 0.25)
        return fit(a, z, d + tailoring(a, z, role == "A"))

    def panel(u, t):
        a = u * TAU
        x, y, _ = fit(a, 99, 0.62)
        delta = smooth(t) * 1.4 * cos(style.pleats * a + 0.66 * t)
        flare = t * (1.32 - 0.32 * t)
        x = mix(x, 28 * sin(a), flare) + delta * sin(a)
        y = mix(y, 1.0 - 26 * cos(a), flare) - delta * cos(a)
        return x, y, mix(99, style.hem, t) + delta * 0.23

    cloth(role + " · Bodice", 160, steps(65), bodice, base, 0.25)
    cloth(role + " · Pleats", 192, steps(41), panel, base, 0.22, True)
    for label, fn, level in [("Neck", bodice, 1), ("Waist", panel, 0), ("Hem", panel, 1)]:
        piping(role + " · " + label, lambda u: fn(u, level), edge, 0.19, 144)
