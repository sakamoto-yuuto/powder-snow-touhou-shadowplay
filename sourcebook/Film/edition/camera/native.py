"""Blender 5.2 native cameras, view switching and local collection selectors."""
import bpy
import numpy as np
from optics import W, H, END, FPS, SENSOR, D, ROOT, BLANK, cutmask, reduce_keys, visibility, spans


def new_group(sc, name, color):
    group = bpy.data.collections.new(name)
    group.color_tag = color
    sc.collection.children.link(group)
    return group


class Keys:
    def __init__(self, obj, name):
        act = bpy.data.actions.new(name)
        slot = act.slots.new('CAMERA' if isinstance(obj, bpy.types.Camera) else 'OBJECT', name)
        self.bag = act.layers.new('Motion').strips.new(type='KEYFRAME').channelbags.new(slot)
        ad = obj.animation_data_create()
        ad.action = act
        ad.action_slot = slot
        self.total = 0

    def add(self, path, i, f, values, mode, group):
        fc = self.bag.fcurves.new(data_path=path, index=i, group_name=group)
        points = fc.keyframe_points
        data = np.column_stack((f,values)).astype('f4', order='C')
        points.add(len(f))
        points.foreach_set('co', data.ravel())
        points.foreach_set('interpolation', np.asarray(mode, dtype='i4'))
        fc.extrapolation = 'CONSTANT'
        fc.update()
        self.total += len(f)

    def track(self, path, f, val, cuts, tolerance, group):
        x = np.asarray(val).reshape(len(f), -1)
        keep, _ = reduce_keys(f, x, cuts, tolerance, path == 'rotation_quaternion')
        linear = (~np.r_[cuts[1:],True])[keep]
        for i in range(x.shape[1]):
            self.add(path, i, f[keep], x[keep,i], linear, group)


def camera(col, name):
    obj = bpy.data.objects.new(name, bpy.data.cameras.new(name + ' | Lens'))
    col.objects.link(obj)
    data = obj.data
    data.sensor_fit = 'HORIZONTAL'
    data.sensor_width = SENSOR
    data.display_size = 8.
    data.show_passepartout = True
    data.passepartout_alpha = 1.
    obj.rotation_mode = 'QUATERNION'
    return obj


def bake(col, tr):
    f, p = tr.f, tr.values
    obj = camera(col, tr.name)
    ortho = bool(p['ortho'][0])
    obj.scale.x = -1. if p['flip'][0] else 1.
    data = obj.data
    data.type = 'ORTHO' if ortho else 'PERSP'
    obj['track'] = tr.tag
    obj['sample_count'] = len(f)
    obj['horizontal_flip'] = bool(p['flip'][0])
    obj['source_ranges'] = ' / '.join(f'{a}–{b}' for a,b in spans(f))
    # Some cuts (notably the medal pickup insert) are inside a cue.
    cuts = cutmask(f)
    cuts[1:] |= (np.abs(np.einsum('ij,ij->i', p['q'][1:],p['q'][:-1])) < .995)
    cuts[1:] |= (np.linalg.norm(np.diff(p['shift'], axis=0), axis=1) > .05)
    cuts[1:] |= (np.abs(np.diff(np.log(p['width'] if ortho else p['lens']))) > .35)
    move = Keys(obj, tr.name + ' | Camera')
    move.track('location', f, p['loc'], cuts, .000035, 'Motion')
    move.track('rotation_quaternion', f, p['q'], cuts, .00000008, 'Motion')
    lens = Keys(data, tr.name + ' | Optics')
    lens.track('ortho_scale' if ortho else 'lens', f, p['width' if ortho else 'lens'],
               cuts, .00001, 'Framing')
    for j,axis in enumerate('xy'):
        lens.track('shift_'+axis, f, p['shift'][:,j], cuts, .000001, 'Framing')
    for j,side in enumerate(('start','end')):
        lens.track('clip_'+side, f, p['clip'][:,j], cuts, .0001, 'Clipping')
    return move.total + lens.total


def actor_name(tag):
    return tag + ' | On screen'


def detail_name(tag):
    return tag + ' | Hands'


def wrist_mask(original):
    """Keep the linked skin and rig. Hide torso on the local insert object only."""
    skin = original.copy()
    skin.name = 'W | Arms only'
    assert skin.library is None and skin.data == original.data
    tree = bpy.data.node_groups.new('W | Forearm insert', 'GeometryNodeTree')
    tree.interface.new_socket(name='Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    tree.interface.new_socket(name='Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    inp = tree.nodes.new('NodeGroupInput')
    out = tree.nodes.new('NodeGroupOutput')
    inp.location, out.location = (0,280), (490,280)
    def math(op, a, b, x, y):
        node = tree.nodes.new('ShaderNodeMath')
        node.operation, node.location = op, (x,y)
        tree.links.new(a,node.inputs[0])
        tree.links.new(b,node.inputs[1])
        return node.outputs[0]
    def maximum(groups, y):
        best = None
        for i,group in enumerate(groups):
            assert group in skin.vertex_groups
            node = tree.nodes.new('GeometryNodeInputNamedAttribute')
            node.data_type = 'FLOAT'
            node.inputs['Name'].default_value = group
            node.location = (-1300+i*195,y)
            v = node.outputs['Attribute']
            best = v if best is None else math('MAXIMUM',best,v,-1300+i*195,y+220)
        return best
    # mesh.vert bit 20 uses the strongest skin influence (ids[:,0]).
    keep = maximum(['upper_arm.L','forearm.L','hand.L','upper_arm.R','forearm.R','hand.R'], 120)
    drop = maximum(['spine','chest','neck','head','clav.L','clav.R'], -430)
    selector = math('LESS_THAN',keep,drop,0,0)
    remove = tree.nodes.new('GeometryNodeDeleteGeometry')
    remove.domain = 'POINT'
    remove.location = (235,280)
    tree.links.new(inp.outputs['Geometry'],remove.inputs['Geometry'])
    tree.links.new(selector,remove.inputs['Selection'])
    tree.links.new(remove.outputs['Geometry'],out.inputs['Geometry'])
    skin.modifiers.new('Forearms', 'NODES').node_group = tree
    return skin


def closeup(tag, source):
    """The film hides the rest of the body in the writing and pickup inserts."""
    subset = bpy.data.collections.new(tag + ' | Insert geometry')
    arm = source.objects[tag+'.Rig']
    if tag=='W':
        allowed = {'W.Hand.L','W.Hand.R','W.Skin'}
    else:
        with np.load(ROOT/f'summer/couture/{tag}.npz') as data:
            allowed = {name for name,part in zip(data['mesh_names'],data['mesh_parts']) if part in (2,5)}
    items = [ob for ob in arm.children if ob.name in allowed]
    assert len(items) == len(allowed)
    while arm:
        subset.objects.link(arm)
        arm = arm.parent
    for item in items:
        subset.objects.link(wrist_mask(item) if item.name=='W.Skin' else item)
    return subset


def insert_frames(tag):
    if tag not in 'WGB':
        return np.empty(0,dtype='i4')
    with np.load(D/'inserts.npz') as f:
        return f[tag]


def actor_instance(tag, name, layer, source, frames):
    inst = bpy.data.objects.new(name, None)
    layer.objects.link(inst)
    inst.empty_display_size = 2.
    inst.instance_type = 'COLLECTION'
    inst.instance_collection = source
    inst['track'] = tag
    keys, hide = visibility(frames)
    act = Keys(inst, name + ' | Director visibility')
    for path in ('hide_viewport', 'hide_render'):
        act.add(path, 0, keys, hide, np.zeros(len(keys)), 'On screen')


def selectors(sc, plan, book):
    """Keep the original linked collections as instances. Only local empties animate."""
    layer = new_group(sc, '02 • Performers', 'COLOR_05')
    for entry in book['files']:
        if not entry['frames']:
            continue
        tag = entry['name']
        source = sc.collection.children[entry['group']]
        assert source.library is not None and not source.is_missing
        assert max(abs(v) for v in source.instance_offset) < 1.e-7
        f = np.asarray([i for i,row in enumerate(plan) if tag in row[1]], dtype='i4')
        detail = np.intersect1d(f,insert_frames(tag))
        actor_instance(tag,actor_name(tag),layer,source,np.setdiff1d(f,detail))
        if len(detail):
            actor_instance(tag,detail_name(tag),layer,closeup(tag,source),detail)
        sc.collection.children.unlink(source)


def create(sc, cameras, names, plan, shots, book=None):
    sc.name = 'POWDER SNOW  /  Director'
    sc.unit_settings.system = 'METRIC'
    sc.unit_settings.scale_length = .01
    sc.frame_start, sc.frame_end = 0, END-1
    sc.render.fps, sc.render.fps_base = FPS, 1.
    sc.render.resolution_x, sc.render.resolution_y = W, H
    sc.render.resolution_percentage = 100
    sc.render.pixel_aspect_x = sc.render.pixel_aspect_y = 1.
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.render.filepath = '//preview/'
    sc.render.use_motion_blur = False
    if book is not None:
        selectors(sc, plan, book)
    group = new_group(sc, '01 • Cameras', 'COLOR_04')
    blank = camera(group, BLANK)
    blank.location = (0., 0., -30000.)
    blank.data.clip_end = 10.
    counts = {tr.name: bake(group, tr) for tr in cameras}
    sc.timeline_markers.clear()
    for row in shots:
        people = row['on_screen'] or '—'
        if row['on_screen'] != row['recorded']:
            people += ' / ' + row['recorded']
        label = row['cue'] + '  ·  ' + people
        mark = sc.timeline_markers.new(label, frame=row['first'])
        mark.camera = bpy.data.objects[row['camera']]
    start = 22050 if names[22050] != BLANK else 26049
    if names[start] == BLANK:
        start = next(i for i,v in enumerate(names) if v != BLANK)
    sc.frame_set(start)
    sc.camera = bpy.data.objects[names[start]]
    bpy.context.view_layer.update()
    for obj in bpy.context.selected_objects:
        obj.select_set(False)
    sc.camera.select_set(True)
    bpy.context.view_layer.objects.active = sc.camera
    sc.sync_mode = 'FRAME_DROP'
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type != 'VIEW_3D':
                continue
            view = area.spaces.active
            view.overlay.show_overlays = False
            view.shading.type = 'SOLID'
            view.shading.color_type = 'MATERIAL'
            view.shading.light = 'STUDIO'
            view.shading.background_type = 'VIEWPORT'
            view.shading.background_color = (.19, .22, .26)
            view.clip_end, view.clip_start = 100000., .05
            view.use_local_camera = False
            view.camera = sc.camera
            reg = view.region_3d
            reg.view_distance, reg.view_location = 270., (0.,0.,90.)
            reg.view_perspective = 'CAMERA'
            reg.view_camera_zoom = 14.
            reg.view_camera_offset = (0.,0.)
    return counts
