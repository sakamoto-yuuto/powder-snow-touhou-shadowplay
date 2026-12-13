"""Continuous shoulder girdle, upper back, arms and opera gloves. Centimetres."""
from math import sin, cos, pi, exp, sqrt
from functools import lru_cache
from kit import mesh, mat


def _sat(t):
    t = max(0.0, min(t, 1.0))
    return t * t * (3 - 2 * t)


def _bell(x, w):
    return exp(-((x / w) ** 2))


def _mix(a, b, t):
    return tuple(u * (1 - t) + v * t for u, v in zip(a, b))


def _interpolate(rows, z):
    """Hermite station interpolation with unevenly spaced tangents."""
    if z <= rows[0][0]:
        return rows[0][1:]
    if z >= rows[-1][0]:
        return rows[-1][1:]
    for j in range(1, len(rows)):
        if rows[j][0] >= z:
            break
    a, b, c, d = rows[max(j - 2, 0)], rows[j - 1], rows[j], rows[min(len(rows) - 1, j + 1)]
    h = c[0] - b[0]
    s = (z - b[0]) / h
    t = s * s * (3 - 2 * s)
    m = s * (1 - s) ** 2 * h / (c[0] - a[0])
    n = s * s * (s - 1) * h / (d[0] - b[0])
    return tuple(
        (1 - t) * v + t * w + m * (w - u) + n * (x - v)
        for u, v, w, x in zip(a[1:], b[1:], c[1:], d[1:])
    )


# Half-width, anterior/posterior extent, paired contour weight.
_CHEST = [
    (94, 15, -10.5, 11.2, 0),
    (98, 13.2, -9.35, 10.2, 0),
    (101, 11.55, -8.63, 8.95, 0),
    (104, 11.18, -8.31, 8.26, 0),
    (107, 11.43, -8.57, 8.12, 0.02),
    (109, 11.83, -8.96, 8.14, 0.063),
    (111, 12.39, -9.57, 8.21, 0.17),
    (113, 13.02, -10.46, 8.31, 0.4),
    (114.7, 13.53, -11.44, 8.44, 0.67),
    (116.5, 13.95, -12.24, 8.53, 0.91),
    (118.3, 14.15, -12.54, 8.57, 1.0),
    (120, 14.17, -12.31, 8.48, 0.947),
    (122, 14.27, -11.47, 8.22, 0.746),
    (124.3, 14.74, -10.08, 7.79, 0.384),
    (127, 16.3, -8.19, 7.05, 0.049),
    (129, 15.0, -6.74, 6.27, 0),
    (130.5, 11.6, -5.56, 5.65, 0),
    (132, 6.2, -4.41, 5.02, 0),
    (133, 4.83, -3.95, 4.67, 0),
    (135, 3.93, -3.45, 4.19, 0),
    (136.5, 3.76, -3.35, 4.04, 0),
    (138, 3.76, -3.46, 4.06, 0),
    (140, 3.89, -3.77, 4.29, 0),
    (142, 4.06, -4.0, 4.53, 0),
    (144, 4.27, -4.32, 4.53, 0),
    (145, 4.18, -4.21, 4.31, 0),
]


@lru_cache(maxsize=8192)
def _chest(z):
    rx, f, b, w = _interpolate(_CHEST, z)
    if z > 132:
        k = 1 - 0.04 * _sat((z - 132) / 7.0)
        mid = (f + b) * 0.5
        return rx * k, mid + (f - mid) * k, mid + (b - mid) * k, w
    return rx, f, b, w


def torso(a, z):
    """Dress block. 0 faces the camera, +pi/2 is character left."""
    rx, f, b, w = _chest(z)
    c = cos(a)
    x = rx * sin(a)
    f += 1.70 * w
    y = (b + f) * 0.5 - (b - f) * 0.5 * c
    if c > 0:
        # A broad continuous upper chest flows into the fitted panels. The
        # widest station sits above the lower turn, where the fabric gathers.
        u = (x / 5.75) ** 2
        spread = exp(0.65 * (1 - u))
        plane = _sat(c / 0.52)
        y -= 3.15 * w * u * spread * plane
        y -= 0.13 * w * _bell(z - 118.35, 4.2) * _bell(abs(x) - 6.4, 4.4) * plane
        y -= 0.17 * _bell(z - 124.35, 2.5) * _bell(abs(x) - 5.6, 4.7) * plane
    return x, y, z


# Horizontal sections. A slight pronation and change of depth at the elbow
# model the forearm without any separate spherical joint.
_ARM = [
    (76, 32.35, -2.4, 1.91, 2.37),
    (77.3, 31.9, -2.2, 2.05, 2.65),
    (79.5, 31.13, -1.85, 2.15, 2.72),
    (81.8, 30.33, -1.50, 2.22, 2.75),
    (85, 29.22, -1.00, 2.55, 2.94),
    (89.4, 27.67, -0.30, 3.10, 3.38),
    (93.6, 26.16, 0.46, 3.46, 3.75),
    (96, 25.20, 0.89, 3.44, 3.67),
    (98.6, 24.32, 1.34, 3.16, 3.33),
    (99.8, 24.0, 1.4, 3.12, 3.22),
    (101.6, 23.52, 1.33, 3.02, 3.29),
    (104, 22.86, 1.20, 3.14, 3.53),
    (108, 21.78, 0.99, 3.41, 3.81),
    (112, 20.65, 0.8, 3.55, 3.89),
    (116, 19.15, 0.4, 3.78, 4.04),
    (118.5, 18.22, 0.22, 3.94, 4.15),
    (120, 17.7, 0.1, 4.05, 4.26),
    (123, 16.57, 0, 4.31, 4.68),
    (125.2, 15.45, 0, 5.00, 4.89),
    (127, 15.25, 0, 4.47, 4.23),
    (129, 14.90, 0, 3.0, 2.94),
]


@lru_cache(maxsize=512)
def _arm(z):
    return _interpolate(_ARM, z)


def _limb(a, z, glove=False):
    x, y, r, s = _arm(z)
    si, co = sin(a), cos(a)
    # Olecranon, radial flexor and the ulnar side at the wrist.
    d = 0.31 * _bell(z - 99.7, 1.54) * max(-co, 0) ** 5
    d -= 0.19 * _bell(z - 100.0 + 0.62 * si, 1.23) * max(co, 0) ** 4
    d += 0.11 * _bell(z - 95.0 + 1.4 * co, 4.0) * max(si, 0) ** 3
    d += 0.083 * _bell(z - 79.0, 0.86) * max(-co, 0) ** 4
    if glove:
        # Tension ridges, shorter on the inside of the arm.
        for h, bias, amt, width in [
            (99.4, 1.1, 0.14, 0.40),
            (100.7, 0.79, 0.10, 0.35),
            (97.45, 1.47, 0.075, 0.46),
            (112.7, -0.68, 0.084, 0.41),
            (81.45, 0.43, 0.073, 0.32),
            (80.45, -0.28, 0.063, 0.27),
        ]:
            q = z - h - bias * si - 0.33 * co
            d += (
                amt
                * (_bell(q, width) - 0.44 * _bell(q + 0.48, width))
                * (0.33 + 0.67 * max(co, 0) ** 2)
            )
    return x + (r + d) * si, y - (s + d) * co, z


def _armpit(i):
    return (14.15 + 0.12 * (i / 5) ** 2, 0.075 + 2.38 * i / 5, 118.5)


def _chest_detail(p):
    x, y, z = p
    u = abs(x)
    if y > 0:
        # Trim the rear deltoid into the scapular plane. The arm's axis
        # stays fixed as the outline passes from the back to the shoulder.
        y -= 0.655 * _bell(u - 13.78, 4.02) * _bell(z - 125.22, 2.68)
    return x, y, z


def _shoulder(j, z, back):
    """One quarter of the outline, centre to deltoid."""
    sign = 1 if back else -1
    c = j * pi / 64
    if back:
        c = pi - c
    side = _interpolate(
        [
            (118.5, 14.27, 2.38, 0.075),
            (120, 13.95, 3.25, 0.08),
            (123, 13.33, 4.56, 0.12),
            (125.5, 13.0, 5.55, 0.15),
            (127.0, 13.0, 5.31, 0.2),
        ],
        z,
    )
    bx, depth, offset = side
    x, y, rx, ry = _arm(min(z, 127))
    if j <= 27:
        p = torso(c, z)
        edge = torso(pi * 37 / 64 if back else pi * 27 / 64, z)
        t = _sat((j - 16) / 11)
        lower = (p[0] + (bx - edge[0]) * t, p[1] + (offset + sign * depth - edge[1]) * t, z)
    else:
        t = (j - 27) / 23
        a0 = -9 * pi / 28 * (1 - 0.76 * _sat((z - 118.5) / 7.2))
        a = a0 + (pi / 2 - a0) * t
        u = (sin(a) - sin(a0)) / (1 - sin(a0))
        lower = (
            bx + (x + rx - bx) * u,
            y
            + sign * ry * cos(a)
            + (offset - y + sign * (depth - ry * cos(a0))) * (1 - _sat(t * 2)),
            z,
        )
    t = _sat((z - 122.5) / 5.2)
    if t > 0:
        angle = j * pi / 100
        rx, front, b, _ = _chest(z)
        if z < 132:
            (rx,) = _interpolate(
                [
                    (122, 20.97),
                    (125, 20.45),
                    (127, 19.72),
                    (128, 19.03),
                    (129, 17.91),
                    (129.65, 16.18),
                    (130.2, 13.22),
                    (130.95, 9.61),
                    (132, 6.2),
                ],
                z,
            )
        h = (b + front) / 2
        k = (b - front) * 0.5
        u = sin(angle)
        # Broader depth around the shoulder cap tapers into the neck.
        upper = (rx * u, h + sign * k * cos(angle) * (1 + 0.34 * u**4 * _sat((132 - z) / 3.5)), z)
        lower = _mix(lower, upper, t)
    return _chest_detail(lower)


class _Loft:
    def __init__(self):
        self.v = []
        self.f = []
        self.indices = {}
        self.glove = []

    def ring(self, points):
        result = []
        for p in points:
            key = tuple(round(v, 6) for v in p)
            if key not in self.indices:
                self.indices[key] = len(self.v)
                self.v.append(tuple(p))
            result.append(self.indices[key])
        return result

    def cap(self, row):
        # Narrow quad strips avoid pathological subdivision on large end caps.
        for j in range(len(row) // 2):
            self.f.append(tuple(dict.fromkeys(row[k] for k in (j, j + 1, -j - 1, -j))))

    def join(self, a, b, glove=False):
        assert len(a) == len(b)
        for i in range(len(a)):
            if glove:
                self.glove.append(len(self.f))
            self.f.append((a[i - 1], a[i], b[i], b[i - 1]))

    def finish(self, name, material, glovemat=None):
        ob = mesh(name, self.v, self.f, material, sub=1)
        if glovemat:
            ob.data.materials.append(glovemat)
            for i in self.glove:
                ob.data.polygons[i].material_index = 1
        return ob


def _mirror(p, side):
    return p[0] * side, p[1], p[2]


def _lower(i, z, base):
    s = 1 if i < 64 else -1
    j = i if s == 1 else 128 - i
    p = _chest_detail(torso(j * pi / 64, z))
    if z < base + 1.2:
        # The concealed terminal section is convex so the closing quad
        # strips keep their order behind the spine and the folded bodice.
        t = _sat((z - base) / 1.2)
        k = 0.92 + 0.08 * t
        rx, f, b, _ = _chest(z)
        flat = (rx * sin(j * pi / 64), (f + b) * 0.5 - (b - f) * 0.5 * cos(j * pi / 64), z)
        p = _mix(flat, p, t)
        p = p[0] * k, p[1] * k, z
    if z > 117.2:
        t = _sat((z - 117.2) / 1.3)
        q = _armpit(j - 32) if 27 <= j <= 37 else _shoulder(min(j, 64 - j), 118.5, j > 32)
        p = _mix(p, (q[0], q[1], z), t)
    return _mirror(p, s)


def _forearm(i, z, glove):
    a = i * pi / 28
    # Keep the material transition inside the rolled edging on both sides.
    if glove:
        z += _sat((z - 112) / 2.75) * _sat((117.2 - z) / 2.45) * (1.02 * sin(a) - 0.13 * cos(a))
    if z > 118.49 and 37 <= i <= 47:
        return _armpit(42 - i)
    p = _limb(a, z, glove)
    if z > 117.2:
        j = (i + 9) % 56
        if j <= 46:
            q = _shoulder(27 + min(j, 46 - j), 118.5, j > 23)
        else:
            q = _armpit(42 - i)
        p = _mix(p, (q[0], q[1], z), _sat((z - 117.2) / 1.3))
    return p


def _upper(i, z):
    j = min(i, 200 - i)
    return _mirror(_shoulder(min(j, 100 - j), z, j > 50), 1 if i <= 100 else -1)


def _glove_border(s, material, edge):
    # Padded rolled lip follows the inclined plane of the upper arm.
    def point(a, h, d):
        z = 114.34 + h + 1.02 * sin(a) - 0.13 * cos(a)
        x, y, z = _limb(a, z, True)
        return s * (x + d * sin(a)), y - d * cos(a), z

    shell = _Loft()
    last = None
    for h, d in [
        (-0.46, -0.08),
        (-0.43, 0.04),
        (-0.37, 0.16),
        (-0.21, 0.22),
        (0.10, 0.255),
        (0.88, 0.24),
        (1.26, 0.29),
        (1.41, 0.30),
        (1.50, 0.27),
        (1.54, 0.15),
        (1.53, 0.015),
        (1.38, -0.10),
    ]:
        row = shell.ring(point(s * i * pi / 28, h, d) for i in range(56))
        if last:
            shell.join(last, row)
        else:
            first = row
        last = row
    shell.join(last, first)
    suffix = "L" if s > 0 else "R"
    shell.finish("B | Satin glove | Turned cuff " + suffix, material)
    for title, h0, rad in [("Silk piping", 1.36, 0.076), ("Bound hem", -0.21, 0.052)]:
        p = _Loft()
        for j in range(8):
            q = j * pi / 4
            d = (0.28 if h0 > 0 else 0.22) + rad * cos(q)
            row = p.ring(point(s * i * pi / 28, h0 + rad * sin(q), d) for i in range(56))
            if j:
                p.join(last, row)
            else:
                first = row
            last = row
        p.join(last, first)
        p.finish("B | Satin glove | " + title + " " + suffix, edge)


def build(role):
    skin = mat("Skin", "#FFE2D6")
    glove = role == "B"
    satin = mat("IrisGlove", "#BAC9F3", 0.39) if glove else None
    base = 102 if glove else 112
    shape = _Loft()
    last = None
    for z in [base, base + 0.45] + list(range(base + 1, 118)) + [117.50, 118.0, 118.5]:
        row = shape.ring(_lower(i, z, base) for i in range(128))
        if last:
            shape.join(last, row)
        else:
            shape.cap(row[::-1])
        last = row
    torso_end = last
    arms = {}
    for s in [1, -1]:
        last = None
        for z in (
            [76, 76.4, 77.3, 78.1, 79.0, 79.5]
            + [79.75 + 0.25 * i for i in range(14)]
            + [84, 85, 86.5, 88, 89.4, 91.0, 92.0, 93.6, 94.5, 95.25]
            + [96 + 0.25 * i for i in range(28)]
            + [103.5, 104, 105, 106, 107, 108, 109, 110, 111]
            + [111.5 + 0.25 * i for i in range(16)]
            + [116, 116.6, 117.2, 117.65, 118.0, 118.5]
        ):
            row = shape.ring(_mirror(_forearm(i, z, glove), s) for i in range(56))
            if s < 0:
                row.reverse()
            if last:
                shape.join(last, row, glove and z <= 114.75)
            else:
                shape.cap(row[::-1])
            last = row
        arms[s] = row if s == 1 else list(reversed(row))
    # At each axilla a shared row becomes the crotch of the Y junction.
    def half(s):
        return (
            [torso_end[(s * i) % 128] for i in range(28)]
            + [arms[s][i % 56] for i in range(-8, 37)]
            + [torso_end[(s * i) % 128] for i in range(37, 65)]
        )

    last = half(1) + half(-1)[-2:0:-1]
    for z in [
        119,
        119.6,
        120.3,
        121,
        121.75,
        122.5,
        123.25,
        124,
        124.7,
        125.4,
        126.0,
        126.5,
        126.9,
        127.25,
        127.55,
        127.85,
        128.15,
        128.45,
        128.75,
        129,
        129.25,
        129.5,
        129.7,
        129.95,
        130.2,
        130.55,
        130.95,
        131.4,
        132,
        132.5,
        133,
        133.8,
        134.6,
        135.5,
        136.5,
        137.5,
        138.5,
        139.5,
        140.5,
        141.5,
        142.5,
        143.5,
        144.5,
        145,
    ]:
        row = shape.ring(_upper(i, z) for i in range(200))
        shape.join(last, row)
        last = row
    shape.cap(row)
    if not glove:
        # The inset shoulder goes into the armscye behind the puffed sleeve.
        def inset(x, y, z):
            u = abs(x)
            k = _sat((u - 9.85) / 3.65) * _sat((17.25 - u) / 3.55)
            t = _sat((z - 117.1) / 2.9) * _sat((131.8 - z) / 2.65)
            return x, y * (1 - 0.34 * k * t), z

        shape.v = [inset(*p) for p in shape.v]
    from anatomy import carve

    ob = shape.finish(role + " | Portrait | Neck, clavicles and arms", skin, satin)
    carve(ob, glove)
    if glove:
        trim = mat("B | Silk thread", "#F3D5A7", 0.38)
        for s in [1, -1]:
            _glove_border(s, satin, trim)
