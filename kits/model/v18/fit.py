"""Contour matching. Measurements are taken in cm from the front/side study, not literal human stature."""
import bpy, numpy as np


def cubic(x, p):
    a, b = np.array(p, dtype="f8").T
    v = np.r_[0.0, (b[2:] - b[:-2]) / (a[2:] - a[:-2]), 0.0]
    i = np.clip(np.searchsorted(a, x, "right") - 1, 0, len(a) - 2)
    d = a[i + 1] - a[i]
    t = np.clip((x - a[i]) / d, 0, 1)
    return (1 - t) ** 2 * ((1 + 2 * t) * b[i] + t * v[i] * d) + t * t * (
        (3 - 2 * t) * b[i + 1] + (t - 1) * d * v[i + 1]
    )


def step(v):
    a = np.clip(v, 0, 1)
    return a * a * (3 - 2 * a)


def balance(x, y, z, part, r):
    # Reference axis from the shoe to the hip, waist, sternum, C7 and ear.
    # Keep the globe, lid and forehead rigid. Allow the nape to turn under the skull.
    if part == "legs":
        # The thighs converge gently into the knees before the calves flare.
        medial = cubic(
            z, [(16, 0), (34, 0.074), (42, 0.187), (51, 0.407), (58, 0.356), (69, 0.161), (78, 0)]
        )
        x = np.sign(x) * np.maximum(0.021, np.abs(x) - medial)
        return x, y, z
    if part in {"face", "hair"}:
        t = np.deg2rad(3.42 if r else 3.18)
        h = 146.45
        yp = y * np.cos(t) + (z - h) * np.sin(t) + (1.64 if r else 1.51)
        zp = h + (z - h) * np.cos(t) - y * np.sin(t)
        if part == "hair":
            a = step((z - 118) / 20)
            # Ends fall vertically from the back of the crown.
            yo = y + cubic(z, [(104, -0.58), (114, -0.49), (125, 0.17), (137, 1.02)])
            yp = yo + (yp - yo) * a
            zp = z + (zp - z) * a
        return x, yp, zp
    side = step(
        (
            np.abs(x)
            - cubic(
                z,
                [
                    (54, 23.3),
                    (79, 21.2),
                    (101, 14.2),
                    (113, 10.7),
                    (124, 7.1),
                    (130, 6.9),
                    (138, 9.5),
                ],
            )
        )
        / 4.7
    )
    # The ribcage rises in a smooth arc, with the humerus hanging posterior to its centre.
    trunk = cubic(
        z,
        [
            (48, 0),
            (70, 0.04),
            (84, 0.23),
            (93, -0.18),
            (101, -0.91),
            (108, -1.32),
            (115, -0.97),
            (120, -0.46),
            (125, 0.31),
            (130, 1.26),
            (134, 1.943),
            (136.5, 2.037),
            (140, 1.564),
            (145, 1.426),
        ],
    )
    arm = cubic(
        z,
        [
            (54, 0.12),
            (78, 0.32),
            (91, 0.51),
            (99, 0.72),
            (108, 1.18),
            (117, 1.98),
            (125, 2.64),
            (131, 2.37),
            (141, 1.47),
        ],
    )
    # Hold a slight hollow below the collarbones, fading into the upper edge of the gown.
    shelf = step((-y - 1.68) / 2.84) * np.exp(-(((z - 127.93) / 2.61) ** 2) - ((x / 9.27) ** 4))
    dy = trunk + (arm - trunk) * side + (0.401 if r else 0.198) * shelf
    x = x * (1 - 0.022 * np.exp(-(((z - 106.1) / 7.6) ** 2)) * (1 - side))
    return x, y + dy, z


def figure(x, y, z, part, r):
    # Transverse contour from the fitting sheet. Keep wrists, rear ribbons
    # and the max. flare of the skirt out of the waist deformation.
    if part in ("hair", "face", "legs", "hands", "sash"):
        return x, y, z
    u = np.abs(x)
    near = step(
        (
            u
            - cubic(
                z,
                [(71, 23), (90, 17), (103, 11.5), (111, 10.8), (119, 9.0), (127, 7.8), (134, 4.4)],
            )
        )
        / 5.2
    )
    # The skirt joins along a V seam. Its side tapers to the waist before
    # the belt everts. Use a shallower dart for B.
    scale = cubic(
        z,
        [
            (70, 1),
            (82, 0.965),
            (94, 0.887),
            (102, 0.79),
            (106, 0.766),
            (110, 0.787),
            (115, 0.833),
            (121, 0.863),
            (126, 0.898),
            (131, 0.935),
            (137, 1),
        ]
        if r
        else [
            (70, 1),
            (82, 0.948),
            (94, 0.871),
            (101, 0.787),
            (104, 0.746),
            (108, 0.714),
            (111, 0.738),
            (116, 0.789),
            (121, 0.81),
            (126, 0.836),
            (131, 0.88),
            (137, 1),
        ],
    )
    lateral = cubic(
        z,
        [
            (76, 1),
            (94, 0.994),
            (105, 0.966),
            (114, 0.946),
            (121, 0.913),
            (127, 0.924),
            (133, 0.945),
            (140, 1),
        ]
        if r
        else [
            (76, 1),
            (94, 0.991),
            (105, 0.945),
            (114, 0.901),
            (121, 0.87),
            (127, 0.885),
            (133, 0.904),
            (140, 1),
        ],
    )
    x = x * (scale + (lateral - scale) * near)
    if r:
        # Thoracic curve. Pull the hanging arms clear of the back profile,
        # then return the lumbar section gradually to the top of the sash.
        kyphosis = cubic(
            z,
            [
                (99, 0),
                (107, -0.27),
                (112, -0.14),
                (119, 1.07),
                (124, 1.395),
                (128, 1.17),
                (133, 0.35),
                (138, 0),
            ],
        )
        y += kyphosis * step((y - 1.1) / 4.1) * (1 - near)
        y += 0.48 * np.exp(-(((z - 128) / 4.4) ** 2)) * step((-y - 2.3) / 3.4) * (1 - near)
        y -= 0.75 * np.exp(-(((z - 115) / 10) ** 2)) * near
        z += (
            np.exp(-(((z - 132.0) / 4) ** 2))
            * (
                0.12 * np.exp(-(((u - 4.1) / 2.25) ** 2))
                + 0.32 * np.exp(-(((u - 11.45) / 2.66) ** 2))
                - 0.28 * step((u - 7.8) / 6.1)
            )
            * step((u - 1.8) / 2.7)
        )
    else:
        # Raise the armhole and the sleeve cap without lifting the neckline.
        z += 0.57 * np.exp(-(((z - 131) / 6.9) ** 2)) * step((u - 4.1) / 6.7)
    return x, y, z


def pose(points, part, r, name):
    # Compare in a single orthographic space. Stations follow the garment
    # seams, the elbow and the wrist, without any camera-specific distortion.
    x, y, z = points.T
    if part in ("face", "hair", "sash"):
        return points
    u = np.abs(x)
    if part == "legs":
        # A uses fuller calves, B uses a straighter shin.
        x *= 1 + (0.012 if r else 0.052) * np.exp(-(((z - 38) / 13.8) ** 2))
        x *= 1 + (0.012 if r else 0.034) * np.exp(-(((z - 60) / 8.6) ** 2))
        if r:
            y += cubic(z, [(0, 1.24), (15, 1.24), (30, 0.67), (48, 1.19), (62, 0.28), (79, 0)])
            y += 0.255 * np.maximum(0, -y - 1.0) * step((12 - z) / 6.0)
        else:
            y -= 0.46 * step((47 - z) / 25.0)
            y += 0.089 * np.maximum(0, -y - 1.0) * step((12 - z) / 6.0)
        x *= cubic(
            z,
            [
                (0, 0.906 if r else 0.971),
                (11, 0.908 if r else 0.961),
                (22, 0.936),
                (30, 0.946),
                (38, 1.0),
                (51, 1.031),
                (59, 1.018),
                (72, 1.0),
            ],
        )
        return points
    # Ease the skirt out of the waist, with a dipped front and rear flounce.
    if (
        part == "dress"
        and any(
            t in name
            for t in ("skirt", "seam", "flounce", "facing", "petticoat", "Crinoline", "pleats")
        )
        and z.max() < 107
    ):
        radius = np.hypot(x, y)
        center = np.minimum(1, abs(y) / np.maximum(radius, 0.1))
        flare = cubic(
            z,
            [
                (58, 0.99),
                (68, 1.006 if r else 0.969),
                (78, 1.061 if r else 1.061),
                (89, 1.082 if r else 1.143),
                (97, 1.059),
                (101, 1.0),
            ],
        )
        x *= flare
        # Extra volume is concentrated on the side gores. The rear seam
        # stays close to the small of the back under the free ribbon loops.
        fan = cubic(
            z,
            [(73, 0), (82, 0.69), (92, 1.54), (96, 1.61), (99, 1.40), (101, 0.88), (103.13, 0)]
            if r
            else [(77, 0), (83, 0.62), (89, 1.63), (94, 2.68), (99, 3.11), (102, 2.04), (104, 0)],
        )
        x += (
            np.sign(x)
            * fan
            * step((u - 3.0) / 4.0)
            * (1 - step((y - 2) / 5.0))
            * (1 - step((-y - 2) / 4.0))
        )
        y *= 1 + (flare - 1) * 0.65 * (1 - step((y - 3.0) / 4.0) * step((z - 84) / 10.0))
        y -= (
            0.56 * step((y - 4) / 4.0) * np.exp(-(((z - 96.3) / 2.73) ** 2)) * step((u - 1.6) / 2.6)
        )
        y -= step((102 - z) / 20) * step((-y + 3) / 14) * (2.17 if r else 0.79)
        if r:
            z -= step((98 - z) / 25.0) * (1.71 * center**2 - 0.45)
        else:
            # A single monotone vertical warp keeps the lower tier behind the
            # overskirt all the way round, including the concealed overlap.
            z += cubic(
                z, [(62, 2.38), (68, 2.17), (72, 1.27), (78, -0.21), (90, -0.11), (99, 0)]
            ) * (1 - center**2)
            z += (
                cubic(z, [(62, 1.07), (67, 0.36), (72, -1.45), (78, -4.03), (87, -2.72), (98, 0)])
                * center**2
            )
    # Move the cuff with the wrist, not with the nearest skirt vertex.
    arm = (
        np.ones_like(z)
        if part == "hands"
        or any(t in name for t in ("Lantern", "Bicep", "Sleeve piping", "Satin glove"))
        else step((u - 9.15) / 2.01) * step((137 - z) / 8.0)
        if part == "body"
        else np.zeros_like(z)
    )
    if part == "body":
        arm = np.maximum(arm, step((117 - z) / 5) * step((u - 8.66) / 2.73))
    rise = cubic(
        z,
        [
            (60, 5.43),
            (75, 4.31),
            (83, 3.76),
            (100, 1.72),
            (115, 2.16),
            (122, 1.62),
            (131, 1.07),
            (141, 0),
        ]
        if r
        else [
            (60, 7.34),
            (76, 6.03),
            (84, 5.67),
            (101, 4.08),
            (114, 3.13),
            (121, 2.59),
            (126, 1.59),
            (131, 0.41),
            (141, 0),
        ],
    )
    lift = cubic(
        z,
        [(90, 0), (102, 0.91), (108, 1.12), (120, 1.76), (128, 1.21), (132, 0.91), (140, 0)]
        if r
        else [
            (93, 0),
            (100, 0.20),
            (106, 0.75),
            (118, 2.64),
            (124, 2.51),
            (129, 1.08),
            (133, 0.46),
            (140, 0),
        ],
    )
    if part in ("hands", "body"):
        x += (
            np.sign(x)
            * arm
            * cubic(
                z,
                [
                    (58, 0.25),
                    (78, -0.35),
                    (91, -0.78),
                    (98, -1.12),
                    (107, -1.7),
                    (115, -1.44),
                    (119, -1.07),
                    (124, -0.42),
                    (130, -0.10),
                ]
                if r
                else [
                    (58, 0.22),
                    (78, -0.83),
                    (88, -1.12),
                    (95, -1.31),
                    (104, -1.22),
                    (109, -1.08),
                    (115, -0.51),
                    (120, -0.10),
                    (128, 0),
                ],
            )
        )
        y += arm * cubic(
            z,
            [(60, -2.17), (75, -2.48), (88, -1.14), (102, 0.30), (115, 0.15), (125, 0)]
            if r
            else [(60, 0.61), (78, 0.29), (95, -0.04), (108, -0.21), (122, 0)],
        )
    if "Breast ribbon" in name:
        x *= 1.118
        y += 0.52
    if "Bicep" in name or "Sleeve piping" in name or "Lantern" in name:
        x -= np.sign(x) * 0.55 * step((121 - z) / 6.5)
    if "Lantern" in name:
        x += np.sign(x) * step((u - 12) / 4.3) * 1.06 * np.exp(-(((z - 120.6) / 4.75) ** 2))
    z += lift * (1 - arm) + rise * arm
    return points


def adjust(verts, part, r):
    x, y, z = np.array(verts).T[:3]
    if part == "face":
        pass
    elif part == "legs":
        # Each leg has its own shin line. Inner thighs keep their spacing underneath the petticoat.
        factor = 0.941 if r else 0.926
        o = cubic(
            z,
            [
                (0, 3.18),
                (12, 3.18),
                (28, 2.69),
                (38, 2.46),
                (48, 2.18),
                (56, 1.43),
                (64, 0.87),
                (72, 0.45),
                (79, 0.08),
                (87, 0),
            ],
        )
        x = np.sign(x) * np.maximum(0.021, abs(x) * factor - o)
        y = y * cubic(z, [(0, 1), (14, 1), (27, 0.958), (51, 0.962), (82, 0.991)])
        z = z + cubic(z, [(0, 0), (11, 0), (26, 1.27), (46, 2.56), (69, 3.06), (90, 2.4)])
    elif part == "hair":
        k = step((140 - z) / 34)
        y = y * (1.0 - 0.122 * k)
        z += k * 2.04
        x = x * (1 - 0.052 * k)
    else:
        # Hands, dress and the anatomically continuous shoulders use an identical smooth cage.
        sleeve = cubic(
            z,
            [
                (47, 0.879),
                (65, 0.881),
                (78, 0.867),
                (94, 0.807),
                (106, 0.794),
                (118, 0.778),
                (126, 0.791),
                (131, 0.819),
                (139, 0.864),
                (146, 0.93),
            ],
        )
        width = cubic(
            z,
            [
                (40, 0.842),
                (59, 0.842),
                (73, 0.831),
                (84, 0.847),
                (94, 0.853),
                (105, 0.847),
                (115, 0.806),
                (122, 0.81),
                (129, 0.826),
                (134, 0.855),
                (140, 0.861),
                (146, 0.937),
            ],
        )
        weight = step(
            (abs(x) - cubic(z, [(45, 25), (70, 24), (91, 19), (109, 13), (130, 10), (150, 10)]))
            / 6.0
        )
        depth = cubic(
            z,
            [
                (40, 0.824),
                (63, 0.821),
                (80, 0.817),
                (106, 0.834),
                (120, 0.849),
                (130, 0.849),
                (137, 0.89),
                (146, 0.932),
            ],
        )
        y = y * (depth + (0.885 - depth) * weight)
        x = x * (width * (1 - weight) + sleeve * weight)
        z = z + cubic(
            z,
            [
                (38, 3.35),
                (69, 3.31 if not r else 3.12),
                (90, 2.8),
                (104, 1.98),
                (119, 2.22),
                (129, 2.25 if r else 2.59),
                (136, 1.07),
                (144, 0),
            ],
        )
    x, y, z = balance(x, y, z, part, r)
    return np.column_stack(figure(x, y, z, part, r)).astype("f")


def fit(obs, part, role):
    for o in obs:
        if o.type not in ["MESH", "CURVE"]:
            continue
        loc = o.matrix_basis.copy()
        m = np.array(loc)
        inv = np.linalg.inv(m)

        def process(pp):
            v = pp.dot(m[:3, :3].T) + m[:3, 3]
            kind = "sash" if "Waist ribbon" in o.name else part
            v = pose(adjust(v, kind, role == "B"), kind, role == "B", o.name)
            return (v.dot(inv[:3, :3].T) + inv[:3, 3]).astype("f")

        if o.type == "MESH":
            raw = o.data.vertices
            b = np.zeros(len(raw) * 3, dtype="f")
            raw.foreach_get("co", b)
            raw.foreach_set("co", process(b.reshape(-1, 3)).ravel())
            o.data.update()
        else:
            if part != "face":
                o.data.bevel_depth *= 0.88
            for sp in o.data.splines:
                gg = sp.bezier_points
                if len(gg):
                    for b, q in zip(gg, process(np.array([p.co[:] for p in gg]))):
                        b.co = q
                elif len(sp.points):
                    for b, q in zip(sp.points, process(np.array([p.co[:3] for p in sp.points]))):
                        b.co = (*q, 1)
