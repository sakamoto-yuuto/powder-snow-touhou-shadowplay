"""Stone jacket, lowered hood, zip, button band and hand pockets."""
from flow import *


def cloth():
    z = np.unique(
        np.r_[
            90.87,
            91.31,
            92.19,
            93.28,
            94.32,
            94.77,
            95.23,
            95.77,
            96.68,
            97.82,
            np.arange(99.21, 139.2, 1.52),
            139.52,
            140.42,
            141.25,
            142.16,
            143.07,
            143.94,
            144.73,
            145.27,
        ]
    )
    v = section("body", z, 56, expo=0.89)
    x, y, h = v.transpose(2, 0, 1)
    t = np.arange(56)[None, :] * np.pi / 28
    # Fold radiating from the vent and from the shoulder seam.
    f = (0.43 * np.cos(11 * t - 0.16 * h) + 0.28 * np.cos(7 * t + 0.3 * h)) * ga(h - 97.54, 2.65)
    f += 0.28 * np.sin(6 * t - 0.1 * h) * ga(h - 139, 4.6)
    x += np.sin(t) * f
    y -= np.cos(t) * f
    y += 0.56 * ramp(-0.5, -10.0, y)
    h -= 2.62 * ramp(139.0, 145.4, h) * ga(x, 6.41) * ramp(2.0, -4.8, y)
    add(
        "Pullover",
        4,
        "Jacket",
        "trunk",
        v,
        {"chest": 24, "waist": 16, "coat_hem": 4},
        {"spinal": (28, 4, len(z) - 2)},
    )
    # Front panels sit over a contrasting powder jersey. Every seam follows the true surface.
    def front(x, z):
        _, r, a, b = sample("body", np.atleast_1d(z)).T
        return (
            0.56
            + 0.5 * (a + b)
            - 0.5 * (b - a) * np.maximum(0.008, 1 - abs(x / r) ** (2 / 0.89)) ** (0.89 / 2)
        )

    def panel(name, za, zb, half, col, off, side=0, n=24, steps=29):
        Z = np.linspace(za, zb, steps)
        a = np.linspace(-1.0, 1.0, 13)
        width = np.broadcast_to(half(Z), (len(Z),))
        X = width[:, None] * a + side
        Z = np.broadcast_to(Z[:, None], X.shape).copy()
        if col == "White":
            Z -= 1.41 * (1.0 - a**2) * ramp(141.0, 144.6, Z)
        if col == "Blue":
            Z -= 1.48 * (1.0 - a**2) * ramp(140.0, 143.5, Z)
        Y = np.stack([front(x, h) for x, h in zip(X, Z)]) - off - 0.09
        Y -= 0.34 * ga(Z - 97.7, 2.52)
        flow_panel(name, col, np.stack((X, Y, Z), 2))

    panel("Centre placket", 125, 143, lambda z: np.full_like(z, 1.25), "Trim", 0.35, steps=18)
    for j, z in enumerate([127.0, 132.0, 137.0]):
        y = front(0.0, z)[0]
        knot(f"Button {j}", 4, "Blue", "trunk", (0.0, y - 0.6, z), (0.39, 0.19, 0.39))


def sleeves():
    for side, s in (("L", 1), ("R", -1)):
        Z = np.r_[
            91.51,
            92.05,
            92.81,
            93.55,
            94.51,
            95.38,
            96.69,
            98.0,
            99.63,
            101.26,
            102.87,
            104.45,
            105.97,
            107.32,
            108.55,
            109.77,
            110.76,
            111.59,
            112.5,
            113.4,
            114.33,
            115.34,
            116.46,
            117.79,
            119.27,
            np.arange(120.8, 138.1, 1.46),
            139.31,
            140.31,
            141.25,
            141.99,
            142.45,
            142.68,
        ]
        v = section("arm", Z, 28, s)
        t = np.arange(28)[None, :] * 2 * np.pi / 28
        x, y, z = v.transpose(2, 0, 1)
        lift = 0.29 * np.sin(5 * t + 0.35 * z) * ga(z - 99, 5.0)
        lift += 0.45 * np.sin(4 * t + 0.48 * z) * ga(z - 112.0, 4.15)
        lift += 0.17 * np.cos(3 * t + 0.20 * z) * ga(z - 126, 8.0)
        lift += 0.35 * ga(z - 113.3 - 0.98 * np.sin(t), 0.95) * np.cos(t)
        x += s * lift * np.sin(t)
        y -= lift * np.cos(t)
        z += 0.53 * np.sin(t) * ga(z - 92.2, 2.26) + 0.33 * np.sin(3 * t) * ga(z - 113.0, 3.2)
        add(
            "Sleeve." + side,
            2,
            "Jacket",
            "arm." + side,
            v,
            {
                "sleeve_root." + side: 32,
                "elbow_up." + side: 21,
                "elbow." + side: 18,
                "elbow_down." + side: 15,
                "wrist." + side: 3,
            },
            {"olecranon." + side: (14, 5, 33)},
        )
        u = section(
            "cuff", np.array([87.78, 88.01, 88.44, 89.16, 90.1, 90.99, 91.61, 92.13, 92.39]), 28, s
        )
        u[:, :, 2] -= 0.44 * np.sin(t)
        add("Rib cuff." + side, 2, "Trim", "forearm." + side, u, {"cuff." + side: 4})
        for j in range(0, 28, 2):
            q = u[1:-1, j].copy()
            q[:, 0] += s * 0.032 * np.sin(t[0, j])
            q[:, 1] -= 0.035 * np.cos(t[0, j])
            trim(f"Knit {j}.{side}", 2, "Jacket", "forearm." + side, bezier(q, 38), 0.095, 8)
