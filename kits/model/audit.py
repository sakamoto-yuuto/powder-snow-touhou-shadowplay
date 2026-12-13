"""Geometry checks from the V18 audit and numerical cross-section comparisons."""
import bmesh
import bpy
from mathutils.bvhtree import BVHTree
import numpy as np


def check_assets():
    assert not bpy.data.libraries
    assert not bpy.data.actions
    assert not any(im.source == "FILE" and im.filepath for im in bpy.data.images)


def coordinates(mesh):
    assert len(mesh.vertices) and len(mesh.polygons) and len(mesh.edges), mesh.name
    xyz = np.empty((len(mesh.vertices), 3), dtype="f")
    mesh.vertices.foreach_get("co", xyz.ravel())
    assert np.isfinite(xyz).all(), mesh.name
    return xyz.astype(float)


def profile(mesh, points):
    """Evaluate X half-span and frontmost Y on 17 horizontal jaw / nose cuts."""
    edges = np.empty((len(mesh.edges), 2), dtype="i")
    mesh.edges.foreach_get("vertices", edges.ravel())
    a, b = points[edges.T]
    cuts = []
    for z in np.linspace(139.5, 148, 17):
        mask = (a[:, 2] < z) != (b[:, 2] < z)
        start = a[mask]
        delta = b[mask] - start
        assert len(start) > 2, (mesh.name, z)
        xy = start[:, :2] + delta[:, :2] * ((z - start[:, 2]) / delta[:, 2])[:, None]
        cuts.append([z, np.ptp(xy[:, 0]) / 2, xy[:, 1].min()])
    return np.round(cuts, 6).tolist()


def compare(result, baseline):
    if baseline.get("study") != "v18":
        raise ValueError("Expected a V18 baseline")
    summary = {}
    for role in "AB":
        old = np.asarray(baseline["profiles_cm"][role], float)
        new = np.asarray(result["profiles_cm"][role], float)
        if (
            old.shape != new.shape
            or not np.isfinite(old).all()
            or not np.array_equal(old[:, 0], new[:, 0])
        ):
            raise ValueError("Incompatible baseline profile for " + role)
        errors = abs(old[:, 1:] - new[:, 1:])
        summary[role] = dict(
            zip(("half_width_mae", "front_y_mae"), errors.mean(axis=0).round(6).tolist())
        )
    return summary


def figures():
    scene = bpy.context.scene
    assert scene.camera.data.type == "ORTHO" and scene.camera.data.ortho_scale == 182
    roots = [ob for ob in scene.objects if ob.type == "EMPTY"]
    assert len(roots) == 2 and all("collection_guide" in root for root in roots)
    dg = bpy.context.evaluated_depsgraph_get()
    result = {"profiles_cm": {}}
    for role in "AB":
        parts = {}
        trees = {"hands": [], "dress": []}
        bounds = []
        for index, part in enumerate(("face", "body", "hair", "dress", "hands", "legs"), 1):
            col = next(c for c in bpy.data.collections if c.name.startswith(f"{role}.{index}  "))
            assert len(col.objects), col.name
            verts = triangles = curves = 0
            for obj in col.objects:
                assert (
                    obj.type in ("MESH", "CURVE")
                    and obj.parent
                    and not obj.hide_render
                    and obj.data.materials[:]
                ), obj.name
                if obj.type == "CURVE":
                    curves += 1
                    assert len(obj.data.splines) and obj.data.bevel_depth > 0, obj.name
                ev = obj.evaluated_get(dg)
                mesh = ev.to_mesh()
                try:
                    points = coordinates(mesh)
                    verts += len(points)
                    triangles += len(mesh.loops) - 2 * len(mesh.polygons)
                    world = np.asarray(ev.matrix_world)
                    xyz = points @ world[:3, :3].T + world[:3, 3]
                    assert np.isfinite(xyz).all()
                    bounds.extend([xyz.min(axis=0), xyz.max(axis=0)])
                    if "Face · orbital cavities" in obj.name:
                        local = np.asarray(obj.parent.matrix_world.inverted() @ ev.matrix_world)
                        result["profiles_cm"][role] = profile(
                            mesh, points @ local[:3, :3].T + local[:3, 3]
                        )
                    if part in trees:
                        bm = bmesh.new()
                        try:
                            bm.from_mesh(mesh)
                            bm.transform(ev.matrix_world)
                            trees[part].append((obj.name, BVHTree.FromBMesh(bm)))
                        finally:
                            bm.free()
                finally:
                    ev.to_mesh_clear()
            parts[part] = dict(
                objects=len(col.objects), curves=curves, vertices=verts, triangles=triangles
            )
        hits = [(n, m) for n, a in trees["hands"] for m, b in trees["dress"] if a.overlap(b)]
        low, high = np.min(bounds, axis=0), np.max(bounds, axis=0)
        assert abs(low[2]) < 0.12 and 160 < high[2] < 174, (low, high)
        assert high[0] < 0 if role == "A" else low[0] > 0
        assert not hits, hits
        assert role in result["profiles_cm"] and parts["face"]["curves"] > 0
        result[role] = dict(
            parts=parts,
            min_xyz=low.round(3).tolist(),
            max_xyz=high.round(3).tolist(),
            hand_dress_intersections=hits,
        )
    return result


def quads(obj, count):
    mesh = obj.data
    points = coordinates(mesh)
    assert count > 0 and all(len(face.vertices) == 4 for face in mesh.polygons)
    for group in ("LOCK", "ARC_profile", "LOOP_throat", "LOOP_cuff.L", "LOOP_cuff.R"):
        assert group in obj.vertex_groups, group
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        assert all(e.is_manifold and e.is_contiguous for e in bm.edges), "open or flipped edge"
        assert len(bm.verts) - len(bm.edges) + len(bm.faces) == 2 * count
    finally:
        bm.free()
    return dict(
        parts=count,
        vertices=len(points),
        quads=len(mesh.polygons),
        groups=len(obj.vertex_groups),
        min_xyz=points.min(axis=0).round(3).tolist(),
        max_xyz=points.max(axis=0).round(3).tolist(),
    )
