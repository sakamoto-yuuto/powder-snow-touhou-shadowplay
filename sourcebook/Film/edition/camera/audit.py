"""Verify published Blender data, including camera evaluation and real vertices."""
from pathlib import Path
import numpy as np
import bpy
from optics import END, W, H, FPS, BLANK, TAGS, compose, project
from native import actor_name, detail_name, insert_frames
from verify import take_bag, sample_curve


def read_camera(tr):
    ob = bpy.data.objects[tr.name]
    assert ob.scale.x == (-1 if tr.values['flip'][0] else 1)
    assert ob.data.type == ('ORTHO' if tr.values['ortho'][0] else 'PERSP')
    assert ob.data.sensor_fit == 'HORIZONTAL' and ob.data.sensor_width == 36.
    p = tr.values.copy()
    body, data = take_bag(ob), take_bag(ob.data)
    def channel(bag, name, size=1):
        return np.column_stack([sample_curve(bag[name,i], tr.f) for i in range(size)])
    p['q'] = channel(body, 'rotation_quaternion', 4)
    p['loc'] = channel(body, 'location', 3)
    p['shift'] = np.column_stack([channel(data,'shift_'+axis) for axis in 'xy'])
    p['clip'] = np.column_stack([channel(data,'clip_'+key) for key in ('start','end')])
    if ob.data.type == 'ORTHO':
        p['width'] = channel(data,'ortho_scale')[:,0]
    else:
        p['lens'] = channel(data,'lens')[:,0]
    return p


def field_points(tr):
    """Compare four off-axis rays plus centre at a subject's depth."""
    m = tr.matrix
    q = np.einsum('nij,nj->ni',m[:,:,:3],tr.root) + m[:,:,3]
    depth = np.divide(q[:,2],q[:,3], out=np.zeros(len(q)), where=q[:,3]>0.)
    depth = np.clip(depth, -.999999, .99999999)
    inv = np.linalg.inv(m)
    pts = []
    for x,y in ((0,0),(-.8,.8),(.8,.8),(-.8,-.8),(.8,-.8)):
        v = inv[:,:,0]*x + inv[:,:,1]*y + inv[:,:,2]*depth[:,None] + inv[:,:,3]
        pts.append(v[:,:3]/v[:,3,None])
    return np.stack(pts,axis=1)


def curves(cameras):
    report = {}
    fields = {}
    for tr in cameras:
        p = read_camera(tr)
        fields[tr.name] = a = field_points(tr)
        m = compose(p)
        err = np.linalg.norm(project(m[:,None],a) - project(tr.matrix[:,None],a), axis=-1)
        signed = np.einsum('nij,nj->ni',tr.matrix[:,:,:3],tr.root) + tr.matrix[:,:,3]
        inside = np.all(np.abs(signed[:,:3]) <= signed[:,3,None],axis=1)
        root_delta = np.linalg.norm(project(m[inside], tr.root[inside]) -
                                    project(tr.matrix[inside], tr.root[inside]), axis=-1)
        worst = int(err.max(axis=1).argmax())
        stats = dict(samples=len(tr.f), ray_samples=err.size,
                     max_ray_px=float(err.max()), worst_frame=int(tr.f[worst]),
                     visible_roots=int(inside.sum()), max_root_px=float(root_delta.max(initial=0.)),
                     max_clip_cm=float(np.max(np.abs(tr.values['clip']-p['clip']))))
        print('CHANNELS', tr.name, stats, flush=True)
        report[tr.name] = stats
        assert max(stats['max_ray_px'],stats['max_root_px']) < .25, (tr.name,stats)
        assert stats['max_clip_cm'] < .002, (tr.name,stats)
    return report, fields


def visible_geometry(graph):
    """Read a deterministic subset of evaluated meshes after all skinning."""
    pts = []
    tags = set()
    for item in graph.object_instances:
        ob = item.object
        if ob.type != 'MESH' or not ob.data.vertices or not ob.original.library:
            continue
        lib = Path(bpy.path.abspath(ob.original.library.filepath)).stem
        if lib in TAGS:
            tags.add(lib)
        if lib != 'Props' and lib not in TAGS:
            continue
        vs = ob.data.vertices
        step = max(1,len(vs)//(2000 if lib == 'T' else 23))
        a = np.array([vs[i].co[:] for i in range(0,len(vs),step)])
        world = np.asarray(item.matrix_world)
        pts.append(a @ world[:3,:3].T + world[:3,3])
    return tags, np.concatenate(pts) if pts else np.empty((0,3))


def readbacks(cameras, names, plan, shots, linked, real):
    sc = bpy.context.scene
    assert sc.render.resolution_x == W and sc.render.resolution_y == H
    assert sc.render.fps == FPS and sc.render.fps_base == 1.
    assert sc.frame_start == 0 and sc.frame_end == END-1
    marks = sorted((m.frame,m.camera.name) for m in sc.timeline_markers)
    assert marks == [(r['first'],r['camera']) for r in shots]
    assert sc.camera.name == names[sc.frame_current]
    assert all(lib.filepath.startswith('//') and not lib.is_missing for lib in bpy.data.libraries)
    rooms = sorted(lib.filepath for lib in bpy.data.libraries)
    assert len(rooms) == (8 if linked else 0), rooms
    if linked:
        frames = np.arange(END)
        for tag in TAGS:
            inst = bpy.data.objects[actor_name(tag)]
            src = inst.instance_collection
            assert Path(bpy.path.abspath(src.library.filepath)).stem == tag
            active = np.array([tag in row[1] for row in plan])
            inserts = np.isin(frames,insert_frames(tag)) & active
            checks = [(inst,active & ~inserts)]
            if inserts.any():
                checks.append((bpy.data.objects[detail_name(tag)],inserts))
            for obj, visible in checks:
                for prop in ('hide_viewport', 'hide_render'):
                    values = sample_curve(take_bag(obj)[prop,0],frames)
                    assert np.array_equal(~visible, values.astype(bool)), (tag, prop)
    channels, fields = curves(cameras)
    tests = {0, 163, 164, 318, 945, 1290, 1625, 2021, 2140, 2790, 3180,
             3406, 3407, 3484, 3681, 3688, 3689, 3733, 3990, 4058, 4276, 4280, 5200, 6300, 8630, 10000, 12540,
             14724, 15063, 16023, 18790, 19954, 22050, 22200, 24250, 24927, 25858,
             26010, 26012, 26049, 26079, 26082, 26510, 26542, 26543, END-1}
    for tr in cameras:
        tests.add(int(tr.f[len(tr.f)//2]))
        tests.add(channels[tr.name]['worst_frame'])
    if not linked:
        tests.update(row['first'] for row in shots)
    results = []
    for f in sorted(tests):
        sc.frame_set(f)
        graph = bpy.context.evaluated_depsgraph_get()
        assert sc.camera.name == names[f], (f, sc.camera.name, names[f])
        tags, verts = visible_geometry(graph) if linked else (set(), np.empty((0,3)))
        if real:
            assert tags == set(plan[f][1]) - {'P'}, (f,tags,plan[f])
        row = dict(frame=f, camera=sc.camera.name, observed=''.join(sorted(tags)), lenses={})
        for tr in cameras:
            i = np.searchsorted(tr.f, f)
            if i == len(tr.f) or tr.f[i] != f:
                continue
            cam = bpy.data.objects[tr.name].evaluated_get(graph)
            matrix = cam.calc_matrix_camera(graph, x=W, y=H) @ cam.matrix_world.normalized().inverted()
            got, ref = np.asarray(matrix, dtype='f8'), tr.matrix[i]
            rays = fields[tr.name][i]
            err = np.linalg.norm(project(got,rays)-project(ref,rays),axis=-1)
            row['lenses'][tr.name] = float(err.max())
            assert err.max() < .3, (f,tr.name,err)
            if names[f] != tr.name or not len(verts):
                continue
            clip = verts @ ref[:,:3].T + ref[:,3]
            good = np.all(np.abs(clip[:,:3]) <= clip[:,3,None],axis=1)
            pts = verts[good]
            dist = np.linalg.norm(project(ref,pts)-project(got,pts),axis=-1)
            row['mesh_samples'] = len(pts)
            row['mesh_error_px'] = float(dist.max(initial=0.))
            assert row['mesh_error_px'] < .3, (f, row)
        if linked:
            print('VIEW',row,flush=True)
        results.append(row)
    return dict(libraries=rooms, curves=channels, native=results,
                native_cameras=sum(len(r['lenses']) for r in results),
                max_native_px=max(max(r['lenses'].values(),default=0.) for r in results),
                mesh_samples=sum(r.get('mesh_samples',0) for r in results),
                max_mesh_px=max(r.get('mesh_error_px',0.) for r in results))
