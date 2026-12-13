"""Relaxed open hands. Distances in cm, depth runs from wrist toward fingertips."""
from math import cos, sin, pi, copysign
import bpy
import bmesh
from kit import mat, mesh

TAU = 2 * pi


def power(v, p):
    return copysign(abs(v) ** p, v)


def point(side, d, across, back, turn=None):
    a = min(0.575, max(0, (d - 0.7) * 0.089)) if turn is None else turn
    x = 31.9 + 0.352 * d - 0.065 * max(0, d - 9)
    y = -2.2 - 0.157 * d + 0.13 * max(0, d - 7)
    return (
        side * (x + cos(a) * back + sin(a) * across),
        y + cos(a) * across - sin(a) * back,
        77.3 - d,
    )


class Loft:
    def __init__(self, side):
        self.v, self.f, self.side = [], [], side

    def add(self, rows, closed=False):
        # Each row starts at dorsal pole, progressing from thumb to little finger.
        n = len(rows[0])
        k = len(self.v)
        for row in rows:
            self.v.extend(row)
        for j in range(len(rows) if closed else len(rows) - 1):
            a, b = k + j * n, k + ((j + 1) % len(rows)) * n
            for i in range(n):
                u = (i + 1) % n
                self.f.append((a + i, b + i, b + u, a + u))
        if not closed:
            self.f.extend(
                [tuple(range(k, k + n)), tuple(range(len(self.v) - 1, len(self.v) - n - 1, -1))]
            )

    def finish(self, prefix, material, sub=0, reverse=False):
        if (self.side == -1) != reverse:
            self.f = [f[::-1] for f in self.f]
        return mesh(prefix, self.v, self.f, material, sub=sub)


def palm(solid, glove):
    # d, half span, half thickness, dorsal shift, span shift, rounding
    sections = [
        (-2.2, 2.43, 1.91, 0, 0, 1),
        (-1.3, 2.59, 2.04, 0, 0, 1),
        (-0.1, 2.65, 2.05, 0, 0, 1),
        (0.6, 2.65, 2.03, 0, 0, 1),
        (1.5, 2.72, 1.98, 0, 0, 1),
        (2.8, 2.98, 1.83, 0.02, -0.08, 0.92),
        (4.3, 3.30, 1.63, 0.10, -0.11, 0.83),
        (5.65, 3.45, 1.45, 0.16, -0.06, 0.75),
        (7, 3.48, 1.26, 0.17, 0, 0.69),
        (7.95, 3.47, 1.11, 0.16, 0.02, 0.64),
        (8.48, 3.30, 0.94, 0.13, 0, 0.73),
        (8.91, 2.97, 0.65, 0.08, -0.05, 0.77),
        (9.16, 2.4, 0.42, 0.06, -0.17, 0.88),
        (9.26, 1.83, 0.22, 0.04, -0.38, 1),
    ]
    rows = []
    for d, w, r, b, u, p in sections:
        row = []
        for i in range(48):
            a = TAU * i / 48
            y = power(sin(a), p)
            arch = min(1, max(0, (d - 2) / 5))
            depth = d - arch * (0.58 * y * y + 0.27 * y)
            relief = -0.32 * arch * y * y
            if glove and 0.3 < d < 2.9:
                relief += 0.073 * sin(3 * a + d * 4)
            row.append(point(solid.side, depth, u + w * y, b + r * power(cos(a), p) + relief))
        rows.append(row)
    solid.add(rows)


def thenar(solid):
    rows = []
    # The thumb pad slopes from the wrist and makes the thumb-index saddle.
    for d, u, b, wide, deep in [
        (1.45, -0.52, -0.54, 0.71, 0.56),
        (2.55, -1.00, -0.72, 1.03, 0.96),
        (3.75, -1.64, -0.91, 1.41, 1.12),
        (5.14, -2.02, -1.01, 1.53, 1.05),
        (6.52, -2.54, -0.96, 1.28, 0.86),
        (7.25, -2.86, -0.93, 0.86, 0.62),
        (7.65, -3.08, -0.91, 0.37, 0.32),
    ]:
        rows.append(
            [
                point(solid.side, d, u + wide * sin(TAU * i / 32), b + deep * cos(TAU * i / 32))
                for i in range(32)
            ]
        )
    solid.add(rows)


def digit(solid, prefix, nail, specs, thumb=False):
    name, base, length, width, u, spread, b, curl = specs
    # Knuckles, intermediate and distal joints and the softly tapered pad.
    sections = [
        (0, 0.77),
        (0.085, 1.08),
        (0.19, 1.00),
        (0.29, 0.931),
        (0.382, 0.878),
        (0.438, 0.904),
        (0.471, 0.901),
        (0.526, 0.829),
        (0.648, 0.761),
        (0.705, 0.781),
        (0.736, 0.765),
        (0.809, 0.728),
        (0.848, 0.713),
        (0.872, 0.689),
        (0.906, 0.647),
        (0.946, 0.535),
        (0.972, 0.406),
        (0.993, 0.24),
        (1, 0.078),
    ]

    def frame(t):
        if thumb:
            u1 = u + spread * (1 - (1 - t) ** 2) + 0.19 * max(0, (t - 0.79) / 0.21)
            b1 = b - curl * (1 - (1 - t) ** 1.4) + 0.12 * max(0, (t - 0.66) / 0.34)
        else:
            u1 = u + spread * t - 0.06 * t * t
            b1 = (
                b
                + 0.21 * sin(pi * t)
                - curl * (0.27 * t + 1.32 * max(0, t - 0.42) + 0.53 * max(0, t - 0.73))
            )
        return base + length * t, u1, b1

    def sample(t, r, phi, inset=0):
        d, u1, b1 = frame(t)
        rot = -1.08 if thumb else u * 0.036
        return point(
            solid.side,
            d,
            u1 + (r * width + inset) * sin(phi + rot),
            b1 + ((1.1 - 0.10 * t) * r * width + inset) * cos(phi + rot),
        )

    solid.add([[sample(t, r, TAU * i / 24) for i in range(24)] for t, r in sections])
    if nail:
        # The nail is a curved shell seated in the pad, not a flat decal.
        shell = Loft(solid.side)
        rows = []
        for (t, r), angle in zip(sections[-7:], [0.115, 0.68, 0.85, 0.87, 0.79, 0.50, 0.08]):
            row = []
            for i in range(16):
                a = TAU * i / 16
                row.append(
                    sample(t, r, angle * power(sin(a), 0.84), -0.061 + 0.108 * power(cos(a), 0.63))
                )
            rows.append(row)
        shell.add(rows)
        shell.finish(prefix + ".Nail." + name, nail, 1)


def fuse(obj):
    """Unite the five digits with the heel and arches, retaining a smooth web."""
    layer = bpy.context.view_layer
    active = layer.objects.active
    try:
        layer.objects.active = obj
        obj.data.remesh_voxel_size = 0.098
        obj.data.remesh_voxel_adaptivity = 0
        with bpy.context.temp_override(
            object=obj, active_object=obj, selected_objects=[obj], selected_editable_objects=[obj]
        ):
            bpy.ops.object.voxel_remesh()
    finally:
        layer.objects.active = active
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    verts = bm.verts[:]
    for _ in range(11):
        bmesh.ops.smooth_vert(
            bm, verts=verts, factor=0.62, use_axis_x=True, use_axis_y=True, use_axis_z=True
        )
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
    obj.data.update()


def cuff(side, prefix):
    rose = mat("Y.Wrist.Rose", "#EE94AC", 0.43)
    white = mat("Y.Wrist.Lace", "#FFF6F5")
    for name, material, profile in [
        (
            "Satin",
            rose,
            [
                (-5.36, 0.13),
                (-5.36, 0.30),
                (-5.26, 0.37),
                (-5.13, 0.36),
                (-4.94, 0.32),
                (-2.62, 0.27),
                (-0.22, 0.32),
                (-0.13, 0.34),
                (-0.035, 0.31),
                (0, 0.15),
                (-0.08, 0.055),
                (-5.28, 0.05),
            ],
        ),
        (
            "Frill",
            white,
            [
                (-6.47, 0.21),
                (-6.42, 0.37),
                (-6.28, 0.37),
                (-5.6, 0.25),
                (-5.1, 0.19),
                (-5.1, 0.06),
                (-5.65, 0.12),
                (-6.34, 0.19),
            ],
        ),
        (
            "Lower lace",
            white,
            [
                (-0.25, 0.13),
                (-0.23, 0.26),
                (0.24, 0.32),
                (0.77, 0.40),
                (0.87, 0.35),
                (0.89, 0.21),
                (0.76, 0.17),
                (0.12, 0.13),
            ],
        ),
    ]:
        solid = Loft(side)
        rows = []
        for d, extra in profile:
            row = []
            for i in range(96):
                a = TAU * i / 96
                f = (
                    max(0, -d - 5.26)
                    if name == "Frill"
                    else max(0, d)
                    if name == "Lower lace"
                    else 0
                )
                z = d - 0.94 * cos(a) - 0.16 * sin(a) + 0.122 * f * cos(10 * a + 0.3)
                off = extra + f * (0.105 + 0.115 * cos(10 * a) + 0.036 * cos(20 * a))
                row.append(
                    point(
                        side,
                        z,
                        (2.68 - 0.066 * d + off) * sin(a),
                        (2.075 - 0.071 * d + off) * cos(a),
                        0,
                    )
                )
            rows.append(row)
        solid.add(rows, closed=True)
        solid.finish(prefix + ".Cuff." + name, material, 1)


def build(role):
    glove = role == "B"
    surface = mat("IrisGlove", "#BAC9F3") if glove else mat("Skin", "#FFE2D6")
    nail = None if glove else mat("Y.Nail.Petal", "#F8CEC7", 0.29)
    for side in (-1, 1):
        prefix = role + ".Hand." + ("L" if side > 0 else "R")
        solid = Loft(side)
        palm(solid, glove)
        thenar(solid)
        # Staggered MCP line and graduated curl toward the little finger.
        for name, d, l, w, u, du, b, c in [
            ("Index", 7.46, 8.07, 0.852, -2.47, -0.67, 0.06, 1.06),
            ("Middle", 7.60, 8.80, 0.876, -0.77, -0.095, 0.26, 1.51),
            ("Ring", 7.40, 8.25, 0.812, 0.94, 0.18, 0.21, 1.80),
            ("Little", 6.93, 6.70, 0.707, 2.45, 0.71, -0.07, 1.78),
        ]:
            digit(
                solid,
                prefix,
                nail,
                (name, d, l, w + 0.028 * glove, u, du, b, c * (1 + 0.07 * side - 0.08 * glove)),
            )
        digit(solid, prefix, nail, ("Thumb", 1.50, 10.21, 0.995, -0.91, -3.64, -0.36, 1.78), True)
        fuse(solid.finish(prefix + ".Glove" if glove else prefix + ".Skin", surface))
        if not glove:
            cuff(side, prefix)
