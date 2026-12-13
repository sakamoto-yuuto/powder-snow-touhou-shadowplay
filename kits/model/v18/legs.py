"""Paired static study. The same set of stations describes the shoe last,
the lining and the foot, so the topline follows the instep in every view."""
from math import pi, sin, cos, exp, radians
from kit import mat, mesh

# cm. Axial stations from malleoli to hip: z, lateral axis, front, back, radius.
LEG = [
    (12.5, 7.64, -1.66, 5.17, 2.51),
    (13.7, 7.64, -1.54, 5.16, 2.36),
    (15.4, 7.66, -1.57, 5.17, 2.32),
    (17.4, 7.69, -1.69, 5.27, 2.42),
    (21, 7.74, -1.99, 5.65, 2.76),
    (25, 7.84, -2.33, 6.23, 3.26),
    (29, 7.96, -2.62, 6.84, 3.80),
    (32, 7.98, -2.80, 7.08, 4.15),
    (35, 7.91, -2.98, 7.00, 4.32),
    (37.6, 7.77, -3.12, 6.61, 4.24),
    (40.5, 7.56, -3.34, 5.86, 4.00),
    (43, 7.33, -3.78, 4.96, 3.67),
    (44.5, 7.20, -4.29, 4.42, 3.55),
    (45.8, 7.15, -4.78, 4.07, 3.57),
    (47, 7.14, -5.08, 3.87, 3.68),
    (48.3, 7.12, -5.23, 3.79, 3.78),
    (49.7, 7.10, -5.32, 3.76, 3.77),
    (51, 7.07, -5.47, 3.80, 3.78),
    (53, 7.06, -5.85, 3.93, 3.98),
    (56, 7.06, -6.53, 4.23, 4.35),
    (60, 7.16, -7.42, 4.68, 4.88),
    (65, 7.43, -8.29, 5.42, 5.54),
    (72, 7.72, -8.61, 6.69, 6.45),
    (79, 7.96, -8.37, 8.41, 7.20),
    (85, 8.1, -7.94, 9.16, 7.53),
    (87, 8.1, -7.73, 9.06, 7.56),
]
N = 24


def sculpt(role, side):
    high_heel = role == "B"
    prefix = role + (" / L / " if side > 0 else " / R / ")
    yaw = radians(0.50 if high_heel else 0.45)
    h = 1.06 if high_heel else 0
    skin = mat("Skin", "#FFE2D6")
    leather = mat(role + " | Patent", "#8E4D3C" if high_heel else "#255353", 0.265)
    shader = leather.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Coat Weight"].default_value = 0.32
    shader.inputs["Coat Roughness"].default_value = 0.20
    edge = mat(role + " | Piping", "#E2AB54" if high_heel else "#D2CA7A", 0.34)
    sole = mat(role + " | Welt", "#6578B0" if high_heel else "#8B314B", 0.42)
    rubber = mat(role + " | Top lift", "#48425A" if high_heel else "#56343F", 0.58)
    heel = mat(role + " | Stacked heel", "#653F36" if high_heel else "#243D45", 0.3)

    def world(x, y, z, twist=1, axis=None):
        # Keep the shoe, instep and heel on a single footprint below the ankle.
        foot = axis is None
        if foot:
            axis = 7.64
        a = yaw * twist
        return (
            side * (axis + x * cos(a) - y * sin(a)),
            y * cos(a) + x * sin(a) + (1.76 if foot else 0),
            z,
        )

    def loft(name, rows, m, sub=2, torus=False):
        # rings run CCW, bottom to top. Bridge the cap across the width
        # to preserve the shank curvature under the arch.
        n = len(rows[0])
        faces = []

        def ix(i, j):
            return i * n + j % n

        for i in range(len(rows) - 1):
            for j in range(n):
                faces.append((ix(i, j), ix(i, j + 1), ix(i + 1, j + 1), ix(i + 1, j)))
        if torus:
            for j in range(n):
                faces.append(
                    (ix(len(rows) - 1, j), ix(len(rows) - 1, j + 1), ix(0, j + 1), ix(0, j))
                )
        for i in [] if torus else [0, len(rows) - 1]:
            for j in range(n // 2):
                cap = tuple(dict.fromkeys(ix(i, k) for k in (j, j + 1, -j - 1, -j)))
                faces.append(cap if i else cap[::-1])
        if side < 0:
            faces = [f[::-1] for f in faces]
        return mesh(prefix + name, [v for row in rows for v in row], faces, m, sub)

    def samples(data, fn):
        return [fn(*data[min(j, N - j)], 1 if j <= N // 2 else -1) for j in range(N)]

    # Topline, higher at the counter. Height delta increases with B's heel.
    rim = [
        (0, -11.6, 3.83, 0),
        (1.50, -11.4, 3.75, 0),
        (2.65, -10.76, 3.69, 0),
        (3.27, -9.45, 3.72, 0.03),
        (3.40, -7.5, 4.09, 0.13),
        (3.22, -5.4, 4.97, 0.38),
        (3.05, -3.32, 6.18, 0.68),
        (2.91, -1.53, 7.35, 0.87),
        (2.85, 0.21, 8.44, 1),
        (2.66, 1.81, 9.33, 1),
        (2.20, 2.95, 9.88, 1),
        (1.36, 3.71, 10.25, 1),
        (0, 4, 10.41, 1),
    ]
    rim = [(x, y, z + h * k) for x, y, z, k in rim]

    def lip(w=0, dz=0):
        return samples(
            rim, lambda x, y, z, s: world(s * x * (1 + w / 3.1), y + (y + 3.8) * w / 7.8, z + dz)
        )

    leg = [lip(-0.39, -1.20), lip(-0.08, -0.36), lip(-0.04, -0.02)]
    # Two contracting rings describe the dorsum and the Achilles insertion.
    for k in (0, 1, 2):
        row = []
        for j in range(N):
            t = 2 * pi * j / N
            x, y, z = rim[min(j, N - j)]
            x *= 1 if j <= N // 2 else -1
            u = sin(t)
            v = cos(t)
            f = (0.33, 0.69, 0.91)[k]
            x = (1 - f) * x + f * (2.40 + 0.20 * max(v, 0)) * u
            y = (1 - f) * y + f * (-3.61 * v)
            z = (1 - f) * z + f * (10.65 + 0.78 * h) + (1 - v) * (0.30, 0.46, 0.49)[k]
            x += u**7 * (0.04, 0.33, 0.46)[k] * (1 if u > 0 else 0.76)
            row.append(world(x, y, z))
        leg.append(row)
    for z, c, fore, back, r in LEG:
        row = []
        for j in range(N):
            a = j * 2 * pi / N
            u, v = sin(a), cos(a)

            def bell(mid, spread):
                return exp(-(((z - mid) / spread) ** 2))

            # lower medial calf, vastus medialis, patella and tibial crest
            x = r * u * (0.982 if high_heel else 1)
            x += max(u, 0) ** 3 * 0.22 * bell(38, 5) - max(-u, 0) ** 3 * (
                0.23 * bell(32, 5) + 0.23 * bell(50, 2.4)
            )
            x += u**7 * 0.32 * bell(12.3 - u * 0.57, 1.09)
            y = 0.5 * (fore + back) - 0.5 * (back - fore) * v
            y -= max(v, 0) ** 9 * (0.27 * bell(47.55, 1.62) + 0.10 * bell(43.8, 1.45))
            y -= max(v * 0.99 - u * 0.14, 0) ** 13 * 0.11 * bell(32, 11)
            y -= max(-v, 0) ** 12 * (0.14 * bell(46.3, 2.2) + 0.09 * bell(36, 6))
            y += max(-v, 0) ** 12 * 0.11 * bell(17, 4)
            row.append(world(x, y, z + h * bell(12, 4), max(0.1, 1 - (z - 12) / 20), c))
        leg.append(row)
    loft("Leg and instep", leg, skin)

    # Sole perimeter and turned-in upper. Toe spring keeps the tip clear.
    last = [
        (0, -16.4, 0.30, 0),
        (1.66, -16.1, 0.225, 0),
        (2.78, -15.27, 0.088, 0),
        (3.47, -13.88, 0.00, 0),
        (3.83, -12.18, 0.00, 0),
        (3.92, -10, 0.00, 0),
        (3.73, -7.53, 0.02, 0.04),
        (3.20, -5.06, 1.57, 0.32),
        (2.80, -2.71, 3.58, 0.81),
        (2.85, -0.16, 4.30, 1),
        (2.68, 2.04, 4.50, 1),
        (1.75, 3.60, 4.57, 1),
        (0, 4.07, 4.60, 1),
    ]
    last = [
        (
            x * (1 - 0.23 * exp(-((j / 2.5) ** 2)) if high_heel else 1),
            y - (0.74 * exp(-((j / 2.5) ** 2)) if high_heel else 0),
            z + h * k,
        )
        for j, (x, y, z, k) in enumerate(last)
    ]

    def base(w, dz):
        return samples(
            last, lambda x, y, z, s: world(s * x * (1 + w / 3.4), y + (y + 6.15) * w / 10.2, z + dz)
        )

    loft(
        "Outsole",
        [
            base(-0.17, 0),
            base(-0.04, 0.005),
            base(0, 0.04),
            base(0, 0.14),
            base(-0.01, 0.19),
            base(-0.13, 0.21),
        ],
        rubber,
    )
    loft(
        "Welt",
        [
            base(-0.1, 0.17),
            base(0.015, 0.19),
            base(0.035, 0.26),
            base(0.035, 0.46),
            base(0.02, 0.53),
            base(-0.09, 0.57),
        ],
        sole,
    )

    def upper(t, bulge, rise):
        row = []
        for j in range(N):
            i = min(j, N - j)
            x, y, z = last[i]
            a, b, c = rim[i]
            front = exp(-((i / 3.4) ** 2))
            x = x * (1 - t) + a * t
            y = y * (1 - t) + b * t
            z = (z + 0.52) * (1 - t) + c * t
            x *= 1 + bulge / 3.45
            y += bulge * (y + 6) / 9 - front * rise * 0.79
            z += front * rise
            row.append(world(x if j <= N // 2 else -x, y, z))
        return row

    loft(
        "Court shoe",
        [
            base(-0.17, 0.49),
            base(-0.03, 0.53),
            upper(0.04, 0.055, 0.02),
            upper(0.17, 0.19, 0.48),
            upper(0.36, 0.30, 0.96),
            upper(0.62, 0.32, 0.98),
            upper(0.86, 0.25, 0.41),
            lip(0.18, -0.13),
            lip(0.15, -0.015),
            lip(0.06, 0.013),
            lip(-0.02, -0.04),
            lip(-0.13, -0.29),
        ],
        leather,
    )
    loft(
        "Rolled throat",
        [
            lip(0.11, -0.19),
            lip(0.20, -0.15),
            lip(0.21, -0.08),
            lip(0.18, 0.008),
            lip(0.075, 0.027),
            lip(-0.025, -0.025),
            lip(-0.09, -0.17),
        ],
        edge,
        torus=True,
    )

    def lift(z, w, d, y):
        def signed(v):
            return (1 if v >= 0 else -1) * abs(v) ** 0.78

        return [
            world(w * signed(sin(j * pi / 8)), y - d * signed(cos(j * pi / 8)), z)
            for j in range(16)
        ]

    w = 0.76 if high_heel else 1.10
    loft(
        "Heel tip",
        [
            lift(0, w - 0.07, w, 0.96),
            lift(0, w, w + 0.07, 0.96),
            lift(0.10, w, w + 0.07, 0.96),
            lift(0.27, w, w + 0.07, 0.96),
            lift(0.30, w - 0.05, w, 0.96),
        ],
        rubber,
    )
    loft(
        "Heel",
        [
            lift(0.25, w - 0.055, w, 0.96),
            lift(0.29, w, w + 0.065, 0.96),
            lift(0.46, w, w + 0.07, 0.96),
            lift(1.77, w + 0.025, w + 0.13, 1.05),
            lift(3.38 + h * 0.74, w + 0.26, w + 0.43, 1.16),
            lift(4.14 + h, 1.76, 1.96, 1.23),
            lift(4.54 + h, 2.38, 2.49, 1.18),
            lift(4.81 + h, 2.53, 2.58, 1.16),
        ],
        heel,
    )


def build(role):
    for side in (-1, 1):
        sculpt(role, side)
