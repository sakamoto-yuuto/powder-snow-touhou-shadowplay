"""Trouser fold placement follows patella, calf and the cloth break over the shoe."""
from flow import *

fingers = {
    "thumb": [
        (24.4, -3.44, 85.2),
        (23.43, -4.73, 82.53),
        (22.93, -5.1, 80.0),
        (23.21, -4.91, 77.22),
    ],
    "index": [
        (25.45, -4.59, 80.65),
        (25.81, -4.7, 77.05),
        (25.16, -4.55, 74.52),
        (23.71, -4.15, 72.4),
    ],
    "middle": [
        (26.25, -2.90, 80.54),
        (26.69, -2.98, 76.50),
        (25.69, -2.64, 73.78),
        (23.91, -2.18, 71.69),
    ],
    "ring": [
        (26.84, -1.20, 80.94),
        (27.05, -1.03, 77.1),
        (26.15, -0.79, 74.53),
        (24.5, -0.41, 72.51),
    ],
    "little": [
        (27.05, 0.39, 81.48),
        (27.34, 0.59, 78.19),
        (26.63, 0.86, 76.04),
        (25.12, 1.15, 74.39),
    ],
}


def legs():
    v = section(
        "pelvis",
        np.r_[
            82.21,
            82.55,
            83.16,
            83.93,
            84.94,
            86.14,
            87.62,
            89.19,
            90.82,
            92.51,
            94.04,
            95.53,
            96.73,
        ],
        40,
        expo=0.89,
    )
    add("Trouser yoke", 6, "Trouser", "pelvis", v, {"belt": 7})
    for side, s in [("L", 1), ("R", -1)]:
        Z = np.r_[
            6.12,
            6.54,
            7.08,
            7.76,
            8.54,
            9.55,
            10.61,
            11.47,
            12.2,
            13.1,
            14.08,
            14.92,
            15.82,
            16.77,
            17.6,
            18.51,
            19.45,
            20.67,
            21.97,
            np.arange(23.15, 47.2, 1.39),
            48.13,
            49.12,
            50.01,
            50.97,
            51.95,
            52.96,
            53.93,
            54.92,
            56.06,
            np.arange(57.32, 89.25, 1.44),
            90.02,
            91.16,
            92.27,
            93.51,
            94.62,
        ]
        v = section("trouser", Z, 32, s, expo=0.946)
        x, y, z = v.transpose(2, 0, 1)
        t = np.arange(32)[None, :] * np.pi / 16
        bulge = 0.17 * np.cos(3 * t + 0.07 * z) * ga(z - 78.0, 13.0)
        bulge += 0.34 * np.sin(3 * t + 0.78 * z + s * 0.8) * ga(z - 51.38, 3.1)
        bulge += 0.31 * np.sin(3 * t + 0.84 * z + s * 0.7) * ga(z - 15.3, 5.4)
        bulge += 0.44 * ga(z - 12.38 - 1.46 * np.sin(t), 0.94) * np.cos(t)
        x -= 0.256 * ramp(65.0, 27.0, z) + 0.16 * ga(z - 12, 5.0)
        x += s * np.sin(t) * bulge
        y -= np.cos(t) * bulge
        z += 0.66 * np.cos(t + 0.48 * s) * ga(z - 7.2, 3.61)
        j = np.argmin(abs(Z - 52))
        add(
            "Pleated trousers." + side,
            6,
            "Trouser",
            "leg." + side,
            v,
            {
                "ankle." + side: 4,
                "knee." + side: j,
                "knee_up." + side: j + 3,
                "knee_down." + side: j - 3,
                "thigh." + side: -14,
            },
            {"crease." + side: (0, 13, len(Z) - 3)},
        )
        shoe(side, s)


def shoe(side, s):
    # Local shoe last. The toes point slightly outward, with a flat, stacked sole.
    def rings(rows):
        t = np.arange(40) * 2 * np.pi / 40
        out = []
        for z, rx, f, b, spread in rows:
            u = power(np.sin(t), 0.72)
            q = power(np.cos(t), 0.76)
            yy = 0.5 * (b + f) - 0.5 * (b - f) * q
            center = 7.72 + spread * (4.72 - yy) * (0.197 + 0.036 * ramp(7.9, 3.0, z))
            xx = center - 0.73 + 0.096 * ramp(7.8, 3.0, z) + 0.984 * rx * u * (1 + 0.124 * q)
            out.append(np.stack([s * xx, yy, np.full(40, z)], 1))
        return np.array(out)

    q = rings(
        [
            (0, 4.33, -15.61, 6.01, 1),
            (0.24, 4.69, -15.94, 6.26, 1),
            (0.53, 4.85, -16.03, 6.36, 1),
            (1.4, 4.9, -16.06, 6.37, 1),
            (2.21, 4.81, -16.02, 6.35, 1),
            (2.5, 4.74, -15.93, 6.27, 1),
            (2.66, 4.68, -15.82, 6.20, 1),
        ]
    )
    add("Rubber sole." + side, 6, "Sole", "foot." + side, q, {"welt." + side: 4})
    q = rings(
        [
            (2.4, 4.67, -15.81, 6.21, 1),
            (2.69, 4.69, -15.78, 6.23, 1),
            (3.24, 4.63, -15.54, 6.18, 1),
            (3.84, 4.43, -14.68, 6.06, 1),
            (4.28, 4.37, -13.21, 6.0, 1),
            (4.78, 4.19, -11.85, 5.96, 1),
            (5.38, 3.98, -10.08, 5.93, 1),
            (6.26, 3.78, -8.39, 5.96, 0.96),
            (7.11, 3.66, -7.16, 5.91, 0.83),
            (7.90, 3.61, -6.05, 5.68, 0.68),
            (8.55, 3.61, -5.11, 5.5, 0.43),
            (9.09, 3.47, -4.42, 5.4, 0.31),
        ]
    )
    add("Sneaker upper." + side, 6, "Shoe", "foot." + side, q)
    for k in [0, 1, 2, 3]:
        y = -11.44 + 1.47 * k
        z = 4.94 + 0.79 * k
        x = 7.19 + 0.219 * (4.72 - y)
        q = bezier(
            [
                (s * (x - 2.69), y - 0.1, z - 0.39),
                (s * (x - 0.55), y - 0.11, z + 0.63),
                (s * (x + 1.98), y + 0.24, z - 0.53),
            ],
            14,
        )
        trim(f"Lace {k}." + side, 6, "White", "foot." + side, q, 0.14, 8, (0, 0, 1))
    for j in [-1, 1]:
        q = bezier(
            [
                (s * (11.03 + j * 3.21), -12.43, 3.01),
                (s * (10.4 + j * 3.36), -9.21, 4.67),
                (s * (8.92 + j * 3.17), -5.41, 6.61),
            ],
            17,
        )
        trim(f"Quarter {j}." + side, 6, "Slate", "foot." + side, q, 0.19, 8, (1, 0, 0))


def hands():
    for side, s in [("L", 1), ("R", -1)]:
        rows = [
            (79.45, 26.31, -2.11, 1.36, 2.54),
            (79.82, 26.26, -2.05, 1.75, 2.92),
            (80.39, 26.13, -2.08, 2.01, 3.13),
            (81.08, 26.12, -2.13, 2.23, 3.39),
            (82, 25.99, -2.13, 2.39, 3.54),
            (83, 25.87, -2.15, 2.47, 3.54),
            (84, 25.66, -2.04, 2.55, 3.43),
            (85.1, 25.41, -1.93, 2.53, 3.25),
            (86.3, 25.29, -1.83, 2.31, 2.91),
            (87.21, 25.24, -1.71, 2.17, 2.84),
            (88.07, 25.19, -1.61, 2.12, 2.73),
            (88.98, 25.11, -1.51, 2.14, 2.74),
            (89.63, 24.98, -1.40, 2.13, 2.78),
        ]
        t = np.arange(24) * np.pi / 12
        v = []
        for z, x, y, r, w in rows:
            a = ramp(89, 79, z) * 0.43
            u = r * np.sin(t)
            b = -w * power(np.cos(t), 0.91)
            v.append(
                np.stack(
                    [
                        s * (x + u * np.cos(a) + b * np.sin(a)),
                        y + b * np.cos(a) - u * np.sin(a),
                        z + (0.54 * np.cos(t) - 0.32 * np.sin(t)) * ramp(82.0, 79.0, z),
                    ],
                    1,
                )
            )
        add("Palm." + side, 5, "Skin", "hand." + side, np.array(v), {"palm." + side: 6})
        for j, (d, knuckles) in enumerate(fingers.items()):
            p = np.asarray(knuckles) * np.array([s, 1.0, 1.0])
            t = np.linspace(0, 3, 22)
            i = np.minimum(t.astype(int), 2)
            u = (t - i)[:, None]
            dp = np.gradient(p, axis=0)
            q = (1 - u) ** 2 * ((1 + 2 * u) * p[i] + u * dp[i]) + u * u * (
                (3 - 2 * u) * p[i + 1] + (u - 1) * dp[i + 1]
            )
            radius = [1.05, 0.878, 0.862, 0.814, 0.72][j] * np.interp(
                t,
                [0, 0.35, 0.82, 1.0, 1.21, 1.74, 2.0, 2.52, 2.76, 2.92, 3.0],
                [1.13, 1.08, 0.926, 0.94, 0.88, 0.823, 0.81, 0.74, 0.65, 0.474, 0.255],
            )
            rows = tube(q, 12, radius, (s, 0, 0), 0.971)
            add(
                d.title() + "." + side,
                5,
                "Skin",
                d + "." + side,
                rows,
                {"knuckle_" + d + "." + side: 7, "distal_" + d + "." + side: 14},
            )
