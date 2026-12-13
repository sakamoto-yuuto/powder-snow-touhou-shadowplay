"""Topology of the eye wells. Coordinates in cm, Z up and -Y towards the lens."""
import math
from math import sqrt, sin, cos, pi, exp, atan2
from kit import mat, ell, cord, mesh, scol
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def sat(t):
    return min(1.0, max(0.0, t))


def smooth(t):
    t = sat(t)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a * (1 - t) + b * t


def mix(a, b, t):
    return tuple(lerp(x, y, sat(t)) for x, y in zip(a, b))


def rgb(h):
    return scol(h)[:3]


def bell(x):
    return exp(-x * x)


class Eye:
    def __init__(self, F):
        self.F = F
        self.cx = F.cx
        self.z = F.eye
        self.r = F.r
        self.h = F.half
        self.rads = (2.272, 1.789, 2.04) if self.r else (2.346, 1.799, 2.088)
        self.slope = 0.362 if self.r else 0.35
        self.y0 = -8.071 if self.r else -8.096
        # Each palpebral opening uses independent tangent-controlled lid arcs.
        # The junctions at the canthi are shared by the tear seam and the skin patch.
        self.tilt = 0.061 if self.r else -0.179
        self.up = 0.963 if self.r else 1.051
        self.dn = 0.989 if self.r else 1.067
        self.a = 0.992 if self.r else 1.084
        self.b = 1.442 if self.r else 1.523
        self.ix = F.cx - (0.089 if self.r else 0.108)
        self.iz = self.z + (0.097 if self.r else 0.114)
        # x in half-eye widths, height in cm and slope dz/dx in this basis.
        if self.r:
            self.upper = (
                (-1, 0.045, 2.45),
                (-0.741, 0.556, 1.37),
                (-0.31, 0.884, 0.405),
                (0.162, 0.975, 0.067),
                (0.556, 0.939, -0.41),
                (0.796, 0.732, -1.456),
                (1, 0.176, -3.277),
            )
            self.lower = (
                (-1, 0.045, -1.942),
                (-0.673, -0.701, -1.539),
                (-0.344, -1.017, -0.156),
                (0.277, -1.026, 0.043),
                (0.601, -0.747, 1.693),
                (1, 0.176, 2.467),
            )
        else:
            self.upper = (
                (-1, 0.217, 2.63),
                (-0.779, 0.654, 1.653),
                (-0.531, 0.942, 0.576),
                (-0.127, 1.057, 0.129),
                (0.329, 1.019, -0.383),
                (0.721, 0.651, -1.531),
                (1, -0.057, -3.586),
            )
            self.lower = (
                (-1, 0.217, -2.975),
                (-0.746, -0.554, -2.111),
                (-0.459, -0.981, -0.425),
                (-0.176, -1.063, -0.035),
                (0.31, -1.045, 0.089),
                (0.66, -0.764, 1.249),
                (1, -0.057, 2.237),
            )

    def bounds(self, t, top=True):
        knots = self.upper if top else self.lower
        for i in range(1, len(knots)):
            if t <= knots[i][0]:
                break
        x, y, g = knots[i - 1]
        xx, yy, gg = knots[i]
        d = xx - x
        q = sat((t - x) / d)
        height = lerp(y, yy, smooth(q)) + d * q * (1 - q) * ((1 - q) * g - q * gg)
        # Ease the abrupt change in tangent within the last millimetres.
        u = t * t
        roundoff = (0.246 if t < 0 else 0.165) * u**4 * sqrt(max(0, 1 - u))
        return self.z + height + roundoff * (1 if top else -1)

    def pos(self, t, top=True):
        return self.cx + self.h * t, self.bounds(t, top)

    def seat(self, u):
        # The temple turns away from the camera faster than an ellipsoid.
        # Seat the whole eye in the socket and soften the unsupported outer rim.
        # The shallow central cornea turns more gently than the peripheral
        # sclera. Keep the far outer quadrant seated under the temple.
        correction = ((0.335 if self.r else 0.298) - 0.211 * u) * bell(u / 1.693)
        return (
            self.y0
            + correction
            + self.slope * u
            + 0.724 * max(0.0, u - 1.52) ** 2
            - 0.302 * smooth((-u - 0.67) / 1.34)
        )

    def globe(self, x, z):
        a, d, b = self.rads
        u = x - self.cx
        return self.seat(u) + d * (1 - sqrt(max(0, 1 - (u / a) ** 2 - ((z - self.z) / b) ** 2)))

    def rim(self, x, z):
        return self.globe(x, z) - 0.076

    def irisR(self, x, z):
        return math.hypot((x - self.ix) / self.a, (z - self.iz) / self.b)

    def surface(self, x, z):
        r = self.irisR(x, z)
        return self.globe(x, z) - 0.009 - 0.082 * max(0, 1 - r * r)

    def sculpt(self, paint):
        F = self.F
        N = 264
        verts = []
        cols = []
        faces = []
        zs = (
            [138.96, 139.015, 139.09, 139.175]
            + [139.25 + 12 * i / 132 for i in range(133)]
            + [151.25 + 10.1 * i / 43 for i in range(1, 44)]
            + [161.405, 161.46, 161.48]
        )
        zl = min(range(len(zs)), key=lambda i: abs(zs[i] - 144.75))
        zh = min(range(len(zs)), key=lambda i: abs(zs[i] - 151.74))
        left, right = 3, 55

        def add(p, c):
            verts.append(tuple(p))
            cols.append(c)
            return len(verts) - 1

        def pigment(x, z):
            u = x - self.cx
            t = z - self.z
            col = rgb("#FFE2D6")
            col = mix(
                col,
                rgb("#FF7974"),
                (0.217 if self.r else 0.255) * bell((x - 4.347) / 1.59) * bell((z - 146.16) / 0.82)
                + 0.20 * bell(x / 0.74) * bell((z - 145) / 0.51),
            )
            col = mix(col, rgb("#E06C74"), 0.49 * bell(x / 1.15) * bell((z - 142.78) / 0.424))
            return mix(
                col,
                rgb("#AE565F"),
                0.104 * bell(u / 2.13) * bell((t - 1.04) / 0.72)
                + 0.051 * bell(u / 2.1) * bell((t + 0.89) / 0.56),
            )

        mapping = {}
        for j, z in enumerate(zs):
            w, f, b = F.ring(z)
            for i in range(-N // 2, N // 2):
                if zl < j < zh and left < abs(i) < right:
                    continue
                theta = 2 * pi * i / N
                x = w * sin(theta)
                y = F.front(x, z) if cos(theta) >= 0 else (f + b) * 0.5 - (b - f) * 0.5 * cos(theta)
                mapping[i, j] = add(
                    (x, y, z), pigment(abs(x), z) if cos(theta) > 0 else rgb("#FFE2D6")
                )
        for j in range(1, len(zs)):
            for i in range(-N // 2, N // 2):
                if zl < j <= zh and left < abs(i + 0.5) < right:
                    continue
                k = i + 1 if i < N // 2 - 1 else -N // 2
                faces.append((mapping[i, j - 1], mapping[k, j - 1], mapping[k, j], mapping[i, j]))
        faces.extend(
            [
                tuple(mapping[i, 0] for i in reversed(range(-N // 2, N // 2))),
                tuple(mapping[i, len(zs) - 1] for i in range(-N // 2, N // 2)),
            ]
        )
        for sign in [1, -1]:
            # Start on the right. Follow the outer patch counterclockwise in the image plane.
            rect = (
                [(i, zl) for i in range(left, right)]
                + [(right, j) for j in range(zl, zh)]
                + [(i, zh) for i in range(right, left, -1)]
                + [(left, j) for j in range(zh, zl, -1)]
            )
            ring = [mapping[sign * i, j] for i, j in rect]
            tracks = []
            for vid in ring:
                x, y, z = verts[vid]
                x = abs(x)
                v = z - self.z - self.tilt * (x - self.cx) / self.h
                u = (x - self.cx) / self.h
                a = atan2(v / (self.up if v > 0 else self.dn), u)
                t = cos(a)
                x0, z0 = self.pos(t, a >= 0)
                tracks.append((x, z, x0, z0, self.rim(x0, z0), t, a))
            # Orbital ridge -> palpebral fold -> rolled edge -> inner pink seam projecting behind sclera.
            def quad(ids):
                nonlocal ring
                for i in range(len(ids)):
                    q = ring[i - 1], ring[i], ids[i], ids[i - 1]
                    faces.append(q if sign > 0 else q[::-1])
                ring = ids

            for q in [1 - i / 32 for i in range(1, 33)]:
                ids = []
                for x, z, x0, z0, y0, t, a in tracks:
                    X = lerp(x0, x, q)
                    Z = lerp(z0, z, q)
                    dist = math.hypot(X - x0, Z - z0)
                    upper = smooth(0.5 + 1.9 * sin(a))
                    cosine = abs(sin(a))
                    y = F.front(X, Z)
                    roll = lerp(0.06, 0.117, upper) * bell((dist - 0.148) / 0.141) - lerp(
                        0.009, 0.036, upper
                    ) * bell((dist - 0.456) / 0.159)
                    y += (
                        (y0 - F.front(x0, z0))
                        * (1 - smooth(dist / lerp(2.452, 1.746, upper)))
                        * (1 - smooth((q - 0.33) / 0.66))
                    )
                    y -= (
                        (roll - roll * 0.334 * bell(dist / 0.123))
                        * (1 - smooth(q * 1.45))
                        * (0.48 + 0.52 * cosine)
                    )
                    u = (X - self.cx) / self.rads[0]
                    v = (Z - self.z) / self.rads[2]
                    if u * u + v * v < 1 and q < 0.99:
                        shell = self.globe(X, Z) - 0.063
                        radius = 0.335 * (1 - smooth((q - 0.56) / 0.42)) * smooth(dist / 0.374)
                        y = (
                            min(y, shell)
                            - 0.25 * radius * max(0, 1 - abs(y - shell) / max(0.0001, radius)) ** 2
                        )
                    c = mix(
                        pigment(X, Z),
                        mix(rgb("#D17E7B"), rgb("#AF6869"), upper),
                        lerp(0.193, 0.253, upper)
                        * bell((dist - 0.05) / 0.197)
                        * (0.57 + 0.43 * cosine),
                    )
                    ids.append(add((sign * X, y, Z), c))
                quad(ids)
            for step in [0.12, 0.4, 0.72, 1]:
                ids = []
                for x, z, x0, z0, y0, t, a in tracks:
                    delta = 0.038 * sin(step * pi) - 0.041 * step
                    X = x0 - delta * cos(a)
                    Z = z0 - delta * sin(a)
                    Y = y0 - 0.019 + 0.37 * step
                    ids.append(add((sign * X, Y, Z), mix(rgb("#DF9589"), rgb("#9D585F"), step)))
                quad(ids)
            # Inner orbital floor is behind the eye and completes the skin shell.
            for q in [0.88, 0.61, 0.31, 0.10]:
                ids = []
                for x, z, x0, z0, y0, t, a in tracks:
                    X = lerp(self.cx, x0, q)
                    Z = lerp(self.z, z0, q)
                    ids.append(add((sign * X, lerp(-4.27, y0 + 0.35, q), Z), rgb("#A2554F")))
                quad(ids)
            hub = add((sign * self.cx, -4.27, self.z), rgb("#A2554F"))
            for i in range(len(ring)):
                tri = (ring[i - 1], ring[i], hub)
                faces.append(tri if sign > 0 else tri[::-1])
        head = mesh(F.p + "01  |  Face · orbital cavities", verts, faces, F.makeup)
        # Sample the final skin rather than the undeformed ellipsoid when
        # laying short cosmetic strokes over the recessed orbital tissue.
        self.skin = BVHTree.FromPolygons(verts, faces)
        # Subtle occlusion beneath the jaw turns with the sculpture and
        # separates the silhouette from the similarly coloured neck in front.
        jaw = rgb("#BD796E")
        for v in head.data.vertices:
            if v.co.z < 144.35:
                cast = (
                    0.263 * smooth((144.35 - v.co.z) / 3.17) * smooth((-v.normal.z - 0.197) / 0.69)
                )
                cols[v.index] = mix(cols[v.index], jaw, cast)
        return paint(head, cols, 0.055, 0.172)

    def skin_y(self, x, z):
        hit = self.skin.ray_cast((x, -18, z), (0, 1, 0), 15)[0]
        return self.F.front(x, z) if hit is None else hit.y

    def make(self, s, paint, grid):
        F = self.F
        p = F.p + ("L · " if s > 0 else "R · ")
        h = self.h
        pale, edge = rgb("#FFFDF9"), rgb("#948999")
        x0, z0 = self.cx, self.z
        # The entire eye is sculpted as a closed, slightly oblique sclera. Its iris sits behind the outer corneal surface.
        nx, ny = 104, 64
        rx, d, rz = self.rads
        vertices = []
        faces = []
        colors = []
        for j in range(ny + 1):
            v = pi * j / ny
            for i in range(nx if j not in [0, ny] else 1):
                a = i * 2 * pi / nx
                x = x0 + rx * sin(v) * cos(a)
                z = z0 + rz * sin(v) * sin(a)
                rr = self.irisR(x, z)
                y = self.seat(x - x0) + d * (1 - cos(v))
                if j < ny * 0.5:
                    y += 0.107 * max(0, 1 - rr * rr)
                vertices.append((s * x, y, z))
                t = (x - x0) / h
                shadow = smooth(1 - (self.bounds(t) - z) / 0.84)
                colors.append(mix(pale, edge, 0.017 + 0.728 * shadow + 0.24 * abs(t) ** 4))
        for i in range(nx):
            faces.append((0, 1 + i, 1 + (i + 1) % nx))
            for j in range(ny - 2):
                a = 1 + j * nx + i
                b = 1 + j * nx + (i + 1) % nx
                faces.append((a, a + nx, b + nx, b))
            a = 1 + (ny - 2) * nx + i
            b = 1 + (ny - 2) * nx + (i + 1) % nx
            faces.append((a, len(vertices) - 1, b))
        white = mesh(
            p + "Sclera · globe", vertices, faces if s > 0 else [f[::-1] for f in faces], F.white
        )
        paint(white, colors, 0.071, 0.24)
        white["optical_axis"] = [s * self.ix, self.y0, self.iz]
        dark, mid, low, ray, deep = [
            rgb(a)
            for a in (
                ["#191831", "#373972", "#678CDE", "#CDEFFF", "#110F24"]
                if self.r
                else ["#221925", "#624337", "#BA8D68", "#FFDFB6", "#211520"]
            )
        ]

        def disc(name, fn, material, n=96, m=38, colored=False, outer=1.0):
            verts = []
            fac = []
            col = []
            for j in range(m + 1):
                r = j / m * outer
                for i in range(n if j > 0 else 1):
                    a = 2 * pi * i / n
                    x = self.ix + self.a * r * cos(a)
                    z = self.iz + self.b * r * sin(a)
                    y, c = fn(x, z, r, a)
                    verts.append((s * x, y, z))
                    col.append(c)
            for i in range(n):
                fac.append((0, i + 1, (i + 1) % n + 1))
                for j in range(m - 1):
                    a = 1 + j * n + i
                    b = 1 + j * n + (i + 1) % n
                    fac.append((a, a + n, b + n, b))
            ob = mesh(p + name, verts, fac if s > 0 else [f[::-1] for f in fac], material)
            return paint(ob, col, 0.232, 0.042) if colored else ob

        def iris(x, z, r, a):
            # The iris dish curves inwards and the limbus recesses under the wet rim.
            k = -sin(a)
            u = k * r
            fibers = (
                0.16
                * (
                    0.35 * sin(37 * a + r * 6)
                    + 0.52 * sin(71 * a + 2 * r)
                    + 0.48 * sin(21 * a - r * 5)
                )
                * bell((r - 0.72) / 0.23)
            )
            pigment = mix(dark, mid, 0.292 + 0.72 * u + fibers * 0.65)
            pigment = mix(
                pigment, low, (0.097 + 1.21 * u + fibers * 0.8) * smooth((r - 0.38) / 0.24)
            )
            pigment = mix(
                pigment,
                ray,
                0.708 * bell((r - 0.582) / 0.042) * sat(k - 0.037) * (0.795 + 0.205 * cos(a * 6)),
            )
            pigment = mix(pigment, ray, 0.29 * sat(k) * bell((r - 0.689) / 0.024))
            pigment = mix(pigment, deep, smooth((r - 0.854) / 0.119))
            return self.globe(x, z) - 0.019 + 0.081 * (1 - r * r), pigment

        disc("Iris · radial stroma", iris, F.iris, 128, 48, True)
        pupil = mat(F.p + "Pupil", "#17142B" if self.r else "#251523", 0.54)
        pupil.node_tree.nodes.get("Principled BSDF").inputs[
            "Specular IOR Level"
        ].default_value = 0.07
        disc(
            "Pupil",
            lambda x, z, r, a: (self.globe(x, z) + 0.034 - 0.058 * r * r, None),
            pupil,
            72,
            10,
            False,
            0.405,
        )
        # Clear top shell: real highlights slide under changes of viewpoint. Keep the broad key reflection weak.
        m = mat("Cornea · clear glaze", "#FFFFFF", 0.115)
        nt = m.node_tree
        if not nt.nodes.get("Tear film"):
            gloss = nt.nodes.new("ShaderNodeBsdfAnisotropic")
            gloss.name = "Tear film"
            gloss.location = (-250, -100)
            gloss.inputs["Roughness"].default_value = 0.085
            through = nt.nodes.new("ShaderNodeBsdfTransparent")
            through.location = (-250, 140)
            mixnode = nt.nodes.new("ShaderNodeMixShader")
            mixnode.location = (30, 80)
            mixnode.inputs[0].default_value = 0.009
            nt.links.new(through.outputs[0], mixnode.inputs[1])
            nt.links.new(gloss.outputs[0], mixnode.inputs[2])
            nt.links.new(mixnode.outputs[0], nt.nodes.get("Material Output").inputs["Surface"])
            if hasattr(m, "surface_render_method"):
                m.surface_render_method = "DITHERED"
        lens = disc(
            "Corneal vault", lambda x, z, r, a: (self.surface(x, z), None), m, 96, 30, False, 1.014
        )
        lens.visible_shadow = False
        # A single pin and a reflected strip open on opposite sides for the two singers.
        # Both conform to the corneal dome, including in profile.
        for j, (dx, dz, w, ht) in enumerate(
            [(-0.414, 0.463, 0.152, 0.187), (0.807, -0.356, 0.176, 0.114)]
            if self.r
            else [(-0.453, 0.469, 0.182, 0.211), (0.864, -0.386, 0.188, 0.112)]
        ):
            x = self.ix + s * dx
            z = self.iz + dz

            def spark(u, v):
                a = pi * 2 * u
                du = cos(a) * v
                dv = sin(a) * v
                if j:
                    xx = x + w * du
                    zz = (
                        z
                        + ht * dv * (1 + (0.32 if self.r else -0.32) * du)
                        + (0.042 if self.r else -0.038) * du
                        + 0.052 * du * du
                    )
                else:
                    xx = x + w * du + 0.024 * dv
                    zz = z + ht * dv
                return s * xx, self.surface(xx, zz) - 0.014 - 0.012 * (1 - v * v), zz

            gem = grid(p + "Reflection " + str(j), spark, 36, 7, F.light, s > 0)
            gem.visible_shadow = False
        # Keep the silk ribbon conformed to the curved rim. Its height becomes
        # width as the tangent turns down through the outer corner.
        def lashsection(t, v):
            x, z = self.pos(t)
            amount = smooth((t + 1) / 0.292)
            outer = smooth((t - 0.48) / 0.54)
            span = (
                0.186
                + 0.142 * bell((t - 0.12) / 0.71)
                + (0.272 if self.r else 0.273) * bell((t - 0.815) / 0.362)
            ) * (0.026 + 0.974 * amount)
            wing = (0.352 if self.r else 0.371) * outer
            xx = x + wing * (v - 0.19)
            zz = z + (v - 0.188) * span * (1.0 - 0.46 * outer)
            return (s * xx, self.rim(x, z) - 0.034 - (0.098 * sin(v * pi) + 0.068 * v) * amount, zz)

        grid(
            p + "Upper lash line",
            lambda u, v: lashsection(sin((u - 0.5) * pi), v),
            122,
            10,
            F.ink,
            s < 0,
        )

        def liner(t, top):
            x, z = self.pos(t, top)
            return Vector((s * x, self.rim(x, z) - 0.062, z))

        def finish(u, v):
            t = 1 - (0.293 if self.r else 0.26) * u**1.4
            x, z = self.pos(t, False)
            a = (1 - u) ** 1.91
            cx, cy, cz = lashsection(1.0, v)
            return (
                s * x + (cx - s * (x0 + h)) * a,
                self.rim(x, z) - 0.034 - (0.098 * sin(v * pi) + 0.068 * v) * a,
                z + (cz - self.bounds(1.0)) * a,
            )

        grid(p + "Outer canthus", finish, 48, 9, F.ink, s < 0)

        def plume(t, dx, dz, depth, w):
            # Inset the fan at its base, then taper to a fine slanted point.
            def blade(u, v):
                a = Vector(lashsection(t + 0.036 * (v - 0.5), 0.303 + 0.634 * v))
                b = Vector(lashsection(t, 0.48))
                tip = b + Vector((s * dx, -depth, dz))
                pos = a.lerp(tip, u)
                pos.z += u * (1 - u) * (w * (v - 0.48) - 0.13)
                pos.y -= 0.31 * u * (1 - u)
                return pos

            grid(p + "Lifted lash", blade, 24, 7, F.ink, s < 0)

        for data in (
            [
                (0.657, 0.477, 0.264, 0.154, 0.124),
                (0.789, 0.603, 0.183, 0.213, 0.197),
                (0.882, 0.567, 0.167, 0.195, 0.159),
                (0.946, 0.515, 0.12, 0.164, 0.082),
            ]
            if self.r
            else [
                (0.688, 0.423, 0.173, 0.147, 0.109),
                (0.819, 0.586, 0.073, 0.166, 0.139),
                (0.945, 0.473, -0.044, 0.149, 0.096),
            ]
        ):
            plume(*data)
        pts = [
            liner(t, False) + Vector((0, 0.044, -0.038))
            for t in [-0.88, -0.68, -0.51, -0.21, 0.19, 0.43, 0.596, 0.71]
        ]
        cord(
            p + "Lid rim",
            pts,
            0.022,
            mat("Lacrimal rose", "#E3A39D", 0.53),
            [0.013, 0.127, 0.66, 0.98, 1, 0.86, 0.31, 0.014],
        )
        pts = []
        for t in [
            -0.938,
            -0.869,
            -0.761,
            -0.632,
            -0.51,
            -0.387,
            -0.26,
            -0.09,
            0.11,
            0.283,
            0.42,
            0.549,
            0.7,
            0.79,
            0.84,
        ]:
            x, z = self.pos(t, True)
            z += 0.34 + 0.146 * (1 - t * t)
            pts.append((s * x, self.skin_y(x, z) - 0.009, z))
        cord(
            p + "Supratarsal crease",
            pts,
            0.024,
            F.fold,
            [
                0.02,
                0.29,
                0.69,
                0.885,
                0.95,
                0.978,
                0.919,
                0.885,
                0.806,
                0.723,
                0.592,
                0.426,
                0.26,
                0.1,
                0.01,
            ],
        )

        def brow(u, v):
            x = 1.697 + 4.536 * u
            z = (151.158 + 0.241 * u if self.r else 150.936 - 0.488 * u) + (
                0.278 if self.r else 0.357
            ) * sin(pi * (u**1.092))
            w = (
                (0.173 if self.r else 0.183)
                * (1 - u**2.05) ** 0.75
                * (0.17 + 0.83 * min(1, u * 8))
            )
            z += (v - 0.5) * w
            return (s * x, self.skin_y(x, z) - 0.031, z)

        grid(p + "Brow arch", brow, 52, 5, F.brow, s < 0)
        for j in range(3):
            x = 4.271 + 0.274 * j
            z = 146.169 + 0.049 * j
            pts = []
            for off in [-1, 0, 1]:
                xx = x + 0.089 * off
                zz = z + 0.121 * off
                pts.append((s * xx, self.skin_y(xx, zz) - 0.006, zz))
            cord(
                p + "Cheek tint", pts, 0.024, mat("Rose watercolor", "#EBA396"), [0.03, 0.98, 0.013]
            )
