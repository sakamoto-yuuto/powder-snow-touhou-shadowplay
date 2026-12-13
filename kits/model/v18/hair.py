"""POWDER SNOW | Sculpted crown, forelocks, coiffures and sweep geometry.
Lengths in centimetres. All strands are editable, solid, tapered mesh sweeps.
"""
from math import sin, cos, pi, sqrt, atan2, exp, copysign, radians
from mathutils import Vector as V
from kit import mat, mesh

TAU = 2 * pi
X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))


def sample(points, t):
    """Cardinal interpolation for section geometry and spine."""
    u = max(0.0, min(1.0, t)) * (len(points) - 1)
    i = min(len(points) - 2, int(u))
    u -= i
    a, b, c, d = (points[max(0, min(k, len(points) - 1))] for k in (i - 1, i, i + 1, i + 2))
    return tuple(
        y + 0.5 * u * ((z - x) + u * ((2 * x - 5 * y + 4 * z - w) + u * (3 * (y - z) + w - x)))
        for x, y, z, w in zip(a, b, c, d)
    )


def solid(name, loops, dye, lining=None, inside=None):
    # The signed volume also handles reflected local frames on the L/R bows.
    n = len(loops[0])
    pts = [p for r in loops for p in r]
    faces = [
        (i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j)
        for i in range(len(loops) - 1)
        for j in range(n)
    ]
    faces.extend([tuple(reversed(range(n))), tuple(range(len(pts) - n, len(pts)))])
    ref = pts[0]

    def vol(f):
        a, b, c, d = (pts[i] - ref for i in f)
        return a.dot(b.cross(c)) + a.dot(c.cross(d))

    if sum(vol(f) for f in faces[:-2]) < 0:
        faces = [f[::-1] for f in faces]
    obj = mesh(name, pts, faces, dye)
    if lining:
        obj.data.materials.append(lining)
        for p in obj.data.polygons:
            if p.index < (len(loops) - 1) * n and inside(p.index // n, p.index % n):
                p.material_index = 1
    return obj


def spow(v, e):
    return copysign(abs(v) ** e, v)


def lock(
    name,
    knots,
    dye,
    width=X,
    power=0.88,
    steps=5,
    n=14,
    bevel=False,
    accent=None,
    ridge=0,
    sheen=None,
):
    """Oriented profiles. Knots specify xyz, half-width, half-depth, optional roll."""
    loops = []
    count = (len(knots) - 1) * steps + 1
    for k in range(count):
        t = k / (count - 1)
        p = sample(knots, t)
        center = V(p[:3])
        tangent = (V(sample(knots, t + 0.0005)[:3]) - V(sample(knots, t - 0.0005)[:3])).normalized()
        axis = width if not callable(width) else width(t)
        u = (axis - tangent * axis.dot(tangent)).normalized()
        v = tangent.cross(u)
        a = p[5] if len(p) > 5 else 0.0
        u, v = u * cos(a) + v * sin(a), v * cos(a) - u * sin(a)
        w, h = max(0.012, p[3]), max(0.009, p[4])
        ring = []
        for j in range(n):
            phi = TAU * j / n
            x, y = spow(cos(phi), power), spow(sin(phi), power)
            y *= 1 + ridge * (0.7 * cos(x * 7 + 2 * t) + 0.3 * sin(x * 12 - 3 * t))
            ring.append(center + w * x * u + h * y * v)
        loops.append(ring)
    if bevel:
        loops.insert(
            0,
            [
                V(knots[0][:3])
                + 0.78 * (q - V(knots[0][:3]))
                - 0.045 * (V(knots[1][:3]) - V(knots[0][:3])).normalized()
                for q in loops[0]
            ],
        )
        loops.append(
            [
                V(knots[-1][:3])
                + 0.86 * (q - V(knots[-1][:3]))
                + 0.055 * (V(knots[-1][:3]) - V(knots[-2][:3])).normalized()
                for q in loops[-1]
            ]
        )
    if sheen:
        # A tapered streak follows the lock's own outer contour.
        shade, start, end, band, radius = sheen
        first, last = round(start * (count - 1)), round(end * (count - 1))
        if not 0 <= first < last < count:
            raise ValueError("Highlight must span at least two samples in [0, 1]")
        knots = []
        for i in range(first, last + 1):
            u = (i - first) / (last - first)
            point = loops[i][band]
            w = 0.012 + radius * sin(pi * u) ** 0.82
            knots.append((*point, w, 0.52 * w))
        lock(name + " | enamel", knots, shade, X, n=8, steps=2)
    return solid(name, loops, dye, accent, lambda i, j: j == n // 4 and 2 < i < count * 0.76)


from styles import STYLES


def build(role):
    """Short rounded cap and staggered strips falling over the nape."""
    style = STYLES[role]
    dye = mat(role + " Crown", style.hair, 0.48)
    highlight = mat(role + " Highlights", style.highlight, 0.38)

    def sample_cap(phi, t, inset=0):
        sweep = 1.64 - 0.45 * cos(phi) + 0.055 * sin(3 * phi)
        theta = 0.025 + t * sweep
        radius = sin(theta)
        ripple = 0.095 * cos(22 * phi + 1.3 * t) * radius
        x = (style.half_width + 1.15 + ripple - inset) * sin(phi) * radius
        y = -(11.15 + ripple - inset) * cos(phi) * radius
        z = 151.25 + (11.65 - inset) * cos(theta)
        return V((x, y, z))

    rings = [[sample_cap(TAU * j / 144, i / 34) for j in range(144)] for i in range(35)]
    rings += [
        [sample_cap(TAU * j / 144, i / 34, 0.85) for j in range(144)] for i in range(34, -1, -1)
    ]
    solid(role + " · Cropped cap", rings, dye)
    for i in range(27):
        phi = 1.09 + 4.10 * i / 26
        length = style.nape_length * (0.67 - 0.30 * cos(phi) + 0.10 * cos(i * 2.1))
        knots = []
        for u in (0, 0.3, 0.55, 0.75, 1):
            turn = phi + 0.13 * u
            p = sample_cap(turn, 0.7 + 0.30 * sin(pi * u * 0.69))
            p.z -= length * u * u
            p.y += 1.3 * u * u
            knots.append((*p, 0.15 + 1.14 * sin(pi * u) ** 0.6, 0.08 + 0.67 * sin(pi * u) ** 0.45))
        lock(
            role + f" · Nape {i:02d}",
            knots,
            dye,
            V((cos(phi), sin(phi), 0)),
            accent=highlight,
            ridge=0.12,
        )
