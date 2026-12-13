"""Analytic, continuous head sculpt + conformal enamel, hand-laid filaments and cut-gem jewelry. Unit cm."""
from kit import *
from orbitals import Eye
from math import sin, cos, pi, exp, sqrt
import bisect
from functools import lru_cache
import numpy as np


def blend(a, b, t):
    t = max(0, min(1, t))
    return tuple(v + (w - v) * t for v, w in zip(a, b))


def C(h):
    return scol(h)[:3]


def tint(o, colors, emit=0, glint=0.22):
    m = o.data.materials[0]
    nt = m.node_tree
    if not nt.nodes.get("Inlay"):
        a = nt.nodes.new("ShaderNodeAttribute")
        a.name = "Inlay"
        a.attribute_name = "Enamel"
        a.location = (-430, 190)
        b = nt.nodes.get("Principled BSDF")
        nt.links.new(a.outputs["Color"], b.inputs["Base Color"])
        b.inputs["Specular IOR Level"].default_value = glint
        if emit:
            nt.links.new(a.outputs["Color"], b.inputs["Emission Color"])
            b.inputs["Emission Strength"].default_value = emit
    attr = o.data.color_attributes.new(name="Enamel", type="FLOAT_COLOR", domain="POINT")
    attr.data.foreach_set(
        "color",
        np.column_stack(
            (np.array(colors, dtype=np.float32), np.ones(len(colors), dtype=np.float32))
        ).ravel(),
    )
    return o


def grid(name, fn, w, h, m, flip=False, colored=False, emit=0):
    v = []
    cl = []
    faces = []
    for j in range(h + 1):
        for i in range(w + 1):
            p = fn(i / w, j / h)
            if colored:
                cl.append(p[1])
                p = p[0]
            v.append(p)
            if j < h and i < w:
                a = j * (w + 1) + i
                f = (a, a + 1, a + w + 2, a + w + 1)
                faces.append(f[::-1] if flip else f)
    o = mesh(name, v, faces, m)
    return tint(o, cl, emit) if colored else o


def e2(x, z):
    return exp(-x * x - z * z)


def gauss(a):
    return exp(-a * a)


class Portrait:
    def __init__(self, role):
        self.r = role == "B"
        self.id = "B" if self.r else "A"
        self.p = "B · " if self.r else "A · "
        self.skin = mat("Skin", "#FFE2D6")
        self.makeup = mat(self.p + "biscuit porcelain", "#FFE2D6", 0.58)
        self.ink = mat(self.p + "velvet lash", "#2D2236" if self.r else "#36232D", 0.58)
        self.fold = mat(self.p + "lid crease", "#B47268" if self.r else "#A76863", 0.7)
        self.brow = mat(self.p + "brow", "#785141" if self.r else "#503644", 0.65)
        self.white = mat(self.p + "sclera", "#FFFFFD", 0.48)
        self.iris = mat(self.p + "cabochon", "#52669F" if self.r else "#905C36", 0.43)
        self.light = mat("White spark", "#FFFFFC", 0.26)
        b = self.light.node_tree.nodes.get("Principled BSDF")
        b.inputs["Emission Color"].default_value = (1, 0.998, 0.98, 1)
        b.inputs["Emission Strength"].default_value = 0.63
        self.rim = mat(self.p + "iris edge", "#202039" if self.r else "#291C27", 0.54)
        self.rose = mat("Rose petal", "#B9575D", 0.6)
        self.lip = mat("Lips · inner line", "#965058", 0.72)
        from styles import STYLES, head_sections

        self.eye = 148.4
        self.cx = STYLES[role].eye_spacing
        self.half = 1.72
        self.q = head_sections(STYLES[role])
        self.zs = [q[0] for q in self.q]

    @lru_cache(maxsize=131072)
    def ring(self, z):
        q = self.q
        i = max(0, min(len(q) - 2, bisect.bisect_right(self.zs, z) - 1))
        a, b, c, d = q[max(0, i - 1)], q[i], q[i + 1], q[min(len(q) - 1, i + 2)]
        dz = c[0] - b[0]
        t = (z - b[0]) / dz
        v = []
        for j in (1, 2, 3):
            sb = (c[j] - a[j]) / (c[0] - a[0]) * dz
            sc = (d[j] - b[j]) / (d[0] - b[0]) * dz
            v.append(
                (1 - t) ** 2 * ((1 + 2 * t) * b[j] + t * sb)
                + t * t * ((3 - 2 * t) * c[j] + (t - 1) * sc)
            )
        w, f, b = v
        # Broad cheek and subtle forehead relief shared by both studies.
        w += 0.10 * gauss((z - 146.5) / 2.3)
        f -= 0.28 * gauss((z - 145) / 3.1)
        return w, f, b

    def front(self, x, z):
        w, f, b = self.ring(z)
        r = min(1, abs(x) / max(0.01, w))
        k = sqrt(max(0, 1 - r * r))
        s = abs(x)
        y = (f + b) * 0.5 - (b - f) * 0.5 * k
        # broad forehead, narrow jaw and self-shadow below bridge
        fade = min(1, max(0, (z - 139.0) / 2.55))
        fade = fade * fade * (3 - 2 * fade)
        y -= (
            r
            * r
            * k
            * k
            * fade
            * (1.37 + 1.84 * gauss((z - 147.14) / 5.02) + 1.68 * gauss((z - 147.86) / 2.01))
        )
        y -= (
            (0.246 if self.r else 0.263)
            * gauss((z - 140.14) / 1.27)
            * k
            * k
            * min(1, max(0, (z - 138.96) / 0.51))
        )
        t = z - self.eye
        u = s - self.cx
        # Round the glabella into a shallow saddle and let a short bridge
        # grow from the cheek. Most of its contour is below the iris.
        n = -(0.222 if self.r else 0.186) * e2(s / 3.74, (z - 147.68) / 1.86)
        tip = 144.954 if self.r else 144.958
        n += (0.553 if self.r else 0.493) * e2(s / 0.794, (z - tip - 0.89) / 1.349)
        n += (0.895 if self.r else 0.919) * e2(s / 0.582, (z - tip) / 0.844)
        n += 0.201 * exp(-s / 0.402) * gauss((z - tip) / 0.363) + 0.123 * e2(
            (s - 0.442) / 0.413, (z - tip + 0.33) / 0.319
        )
        n += 0.182 * e2(s / 0.96, (z - 143.71) / 0.86)
        n += (0.267 if self.r else 0.231) * e2(s / 1.156, (z - 143.06) / 0.374) + (
            0.204 if self.r else 0.237
        ) * e2(s / 1.127, (z - 142.42) / 0.315)
        n -= 0.085 * e2((s - 1.272) / 0.593, (z - (142.921 if self.r else 142.634)) / 0.272)
        n -= (0.055 if self.r else 0.037) * e2(s / 1.15, (z - 141.705) / 0.265)
        n += 0.069 * e2((s - 3.66) / 2.84, (z - 145.78) / 1.42)
        # Prevent a secondary hollow under the outer lower lid. The malar
        # surface rolls all the way out to the temple, leaving the chin alone.
        n += (0.731 if self.r else 0.56) * e2((s - 5.437) / 1.416, (z - 146.404) / 1.301)
        n -= 0.098 * e2((s - 3.843) / 1.329, (z - 145.41) / 1.12)
        n += (
            0.146 * e2(u / 2.49, (t - 2.02) / 0.69)
            - 0.54 * e2((u + 0.25) / 2.49, t / 1.78)
            + 0.371 * e2((u - 2.00) / 1.58, t / 2.14)
        )
        return y - n * min(1, k * 4)

    def ear(self, s):
        p = self.p + ("L · " if s == 1 else "R · ")
        ax = Vector((s * 0.68, 1.004, 0.0))
        ay = Vector((s * 0.83, -0.86, 0.0))
        up = Vector((s * 0.079, 0.09, 1))
        dx = 0.271 if self.r else 0.099
        dz = 0.589 if self.r else 0.078
        dy = 0.436 if self.r else 0.355

        def ecc(x, y, z):
            return (
                Vector((s * (6.793 + dx), 0.15 + dy, 146.59 + dz))
                + ax * x
                + ay * y
                + up * (z + 0.49 * max(0, (z + 1.36) / 3.52))
            )

        # Solid pinna: the rolled helix continues around the back into the
        # attachment under the skull. Shared poles and a welded perimeter avoid
        # a second disc showing through in the rear three-quarter view.
        seg, rings = 84, 60
        verts = []
        cols = []
        faces = []
        for j in range(rings + 1):
            ang = pi * j / rings
            v = sin(ang)
            c = cos(ang)
            for i in range(1 if j in (0, rings) else seg):
                a = 2 * pi * i / seg
                z = 2.218 * v * sin(a)
                x = 1.425 * v * cos(a) * (1 + 0.237 * v * sin(a)) + 0.13 * z
                x -= 0.139 * gauss((z + 1.897) / 0.614)
                # Convex outer lip and shallow concha. The rear volume softens into
                # the head on the lower forward quadrant, behind the earring post.
                base = 0.082 + 0.054 * v * v
                if not self.r:
                    base += 0.396 * gauss((x + 0.869) / 0.795) * gauss((z - 0.819) / 1.32)
                if c >= 0:
                    y = base + c * (
                        0.067 + 0.511 * gauss((v - 0.834) / 0.144) - 0.107 * gauss(v / 0.558)
                    )
                    y += 0.054 * gauss((z + 1.558) / 0.613) * c
                    blush = 0.647 * (1 - v) ** 0.562 + 0.085 * gauss((z - 0.37) / 0.638) * gauss(
                        (x - 0.252) / 0.788
                    )
                else:
                    y = base + c * (
                        0.714
                        + 0.247 * gauss((x + 0.861) / 0.864)
                        + 0.116 * gauss((z + 1.029) / 0.975)
                    )
                    blush = 0.042 - 0.197 * c
                verts.append(ecc(x, y, z))
                cols.append(blend(C("#FFE3D7"), C("#BF7168"), blush))
        for i in range(seg):
            k = 1 + i
            n = 1 + (i + 1) % seg
            faces.append((0, k, n))
            for j in range(rings - 2):
                a = k + j * seg
                b = n + j * seg
                faces.append((a, a + seg, b + seg, b))
            a = k + (rings - 2) * seg
            b = n + (rings - 2) * seg
            faces.append((a, len(verts) - 1, b))
        ear = mesh(
            p + "Pinna",
            verts,
            faces if s > 0 else [f[::-1] for f in faces],
            mat("Pearl skin ear", "#F9D0BD"),
        )
        tint(ear, cols, 0.033)
        a = [
            (-0.74, 0.78, 0.05),
            (-0.402, 0.931, 0.43),
            (0.094, 0.749, 1),
            (0.302, 0.384, 1),
            (0.293, -0.22, 0.71),
            (-0.381, -0.733, 0.051),
        ]
        cord(
            p + "Anthelix",
            [ecc(x, 0.094, z) for x, z, q in a],
            0.182,
            mat("Ear · almond", "#EFB6A3", 0.64),
            [q for x, z, q in a],
        )

    def smile(self):
        def point(x, z, d=0.04):
            return (x, self.front(x, z) - d, z)

        for a in [-1, 1]:
            cord(
                self.p + "Nose · alar plane",
                [
                    point(x * a, z - (0.435 if self.r else 0.448), 0.021)
                    for x, z in [(0.126, 144.768), (0.279, 144.803), (0.394, 144.881)]
                ],
                0.017,
                mat("Peach", "#D78F80"),
                [0.035, 1, 0.03],
            )
        w = 1.372 if self.r else 1.391

        def path(t):
            return (
                (142.755 if self.r else 142.442)
                + (0.217 if self.r else 0.221) * (t * t)
                + (0.037 * t if self.r else 0.016 * t)
                - 0.008 * gauss(t / 0.29)
            )

        def lips(u, v):
            t = u * 2 - 1
            z = path(t) + ((v - 0.5) * (0.102 if self.r else 0.101)) * (
                0.025 + max(0, 1 - t * t) ** 0.56
            )
            return point(w * t, z, 0.038)

        grid(self.p + "Half smile", lips, 64, 4, self.lip)
        for s in [1, -1]:
            a = [(0.71, 0.1), (0.92, 0.96), (1, 0.75), (1.024, 0.02)]
            cord(
                self.p + "Dimple",
                [point(s * w * t, path(s * t), 0.046) for t, b in a],
                0.046,
                self.lip,
                [b for t, b in a],
            )
        cord(
            self.p + "Lower lip",
            [
                point(x, path(0) - 0.312 + 0.052 * x * x, 0.022)
                for x in [-0.51, -0.322, -0.076, 0.225, 0.418]
            ],
            0.048,
            mat("Lip gloss", "#FFF1E1", 0.26),
            [0.08, 0.69, 0.95, 0.63, 0.07],
        )

    def go(self):
        orb = Eye(self)
        orb.sculpt(tint)
        for s in [-1, 1]:
            orb.make(s, tint, grid)
            self.ear(s)
        self.smile()
        self.ring.cache_clear()


def build(role):
    Portrait(role).go()
