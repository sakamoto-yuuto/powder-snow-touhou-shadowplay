import bpy, time, importlib
from mathutils import Vector
from kit import scol
from math import radians, cos, sin

scene = bpy.context.scene


def log(msg):
    print("STUDIO:", msg, flush=True)


def collection(name, base=None):
    c = bpy.data.collections.new(name)
    (base or scene.collection).children.link(c)
    return c


def move(ob, c):
    for sub in list(ob.users_collection):
        sub.objects.unlink(ob)
    c.objects.link(ob)


def empty(name, c):
    root = bpy.data.objects.new(name, None)
    c.objects.link(root)
    root.empty_display_type = "CIRCLE"
    root.empty_display_size = 5.6
    return root


def setup():
    if not bpy.app.background or bpy.data.filepath:
        raise RuntimeError("Use build.py in a fresh background process")
    global room, cam
    bpy.ops.wm.read_factory_settings(use_empty=True)
    global scene
    scene = bpy.context.scene
    scene.name = "POWDER SNOW   /   造型室"
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 0.01
    room = collection("00    /    Atelier")
    scene.render.engine = "CYCLES"
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.cycles.sample_clamp_indirect = 3.0
    scene.render.use_persistent_data = True
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.compression = 22
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.exposure = -0.245
    world = scene.world = bpy.data.worlds.new("Skylight")
    world.use_nodes = True
    nt = world.node_tree
    back = nt.nodes.get("Background")
    back.inputs["Color"].default_value = (0.87, 0.914, 1, 1)
    back.inputs["Strength"].default_value = 0.45
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.location = (360, 230)
    out = nt.nodes.get("World Output")
    out.location = (600, 200)
    path = nt.nodes.new("ShaderNodeLightPath")
    path.location = (-480, 300)
    flat = nt.nodes.new("ShaderNodeBackground")
    flat.location = (-50, -130)
    flat.inputs[0].default_value = scol("#ECEEF4")
    nt.links.new(path.outputs[0], mix.inputs[0])
    nt.links.new(back.outputs[0], mix.inputs[1])
    nt.links.new(flat.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    cam = bpy.data.objects.new("Camera  /  Atelier", bpy.data.cameras.new("Portrait Ortho"))
    room.objects.link(cam)
    scene.camera = cam
    cam.data.type = "ORTHO"
    cam.data.clip_start = 1
    cam.data.clip_end = 3500

    def key(name, loc, power, size, rgb):
        d = bpy.data.lights.new(name, "AREA")
        d.shape = "DISK"
        d.size = size
        d.energy = power
        d.color = rgb
        a = bpy.data.objects.new(name, d)
        room.objects.link(a)
        a.location = loc
        a.rotation_euler = (Vector((0, 0, 115)) - a.location).to_track_quat("-Z", "Y").to_euler()

    key("Silk  /  key", (-160, -204, 307), 503000, 186, (1, 0.91, 0.83))
    key("Diffusion  /  fill", (178, -170, 175), 178000, 196, (0.81, 0.89, 1))
    key("Hair  /  edge", (92, 133, 223), 313000, 142, (1, 0.915, 0.89))
    key("Ribbon  /  edge", (-160, 92, 196), 212000, 122, (0.77, 0.88, 1))
    key("Catch  /  softbox", (-36, -210, 117), 63500, 117, (1, 0.94, 0.94))


def model(role, mods=("face", "body", "hair", "dress", "hands", "legs")):
    n = "Study A" if role == "A" else "Study B"
    top = collection(("01" if role == "A" else "02") + "    /    " + n)
    root = empty(n, top)
    titles = {
        "face": "Face   |   头雕与五官",
        "hair": "Hair   |   发束与头饰",
        "body": "Shoulders   |   肩颈与臂",
        "dress": "Gown   |   演出服",
        "hands": "Hands   |   双手",
        "legs": "Legs   |   腿与鞋",
    }
    for j, mod in enumerate(mods):
        a = time.time()
        sub = collection(role + f".{j+1}    /    " + titles[mod], top)
        prev = set(bpy.data.objects)
        importlib.import_module(mod).build(role)
        obs = list(set(bpy.data.objects) - prev)
        import fit

        fit.fit(obs, mod, role)
        for o in obs:
            move(o, sub)
            if not o.parent:
                o.parent = root
        log(f"{n} {mod} {len(obs)} objects {time.time()-a:.2f}s")
    return root


def shot(ctr, ang, width, reso, elev=0):
    W, H = reso
    a = radians(ang)
    e = radians(elev)
    p = Vector(ctr)
    cam.location = p + Vector((sin(a) * cos(e), -cos(a) * cos(e), sin(e))) * 530
    cam.rotation_euler = (p - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.ortho_scale = width
    scene.render.resolution_x = W
    scene.render.resolution_y = H
    bpy.context.view_layer.update()
