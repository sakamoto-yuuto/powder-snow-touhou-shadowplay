"""Fifth version, exactly matching the two current close-up cameras."""
from pathlib import Path
import sys, bpy, hashlib
base = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(base/'src'))
import stage as s, edition as ed
saved = base/'Tests/focus/before/V5.blend'
assert hashlib.sha256(saved.read_bytes()).hexdigest() == '041afde6ad620536d1d5bd8cb3d533aa151c35c5880a47f0a33d07d47a163170'
bpy.ops.wm.open_mainfile(filepath=str(saved), load_ui=False)
sc = s.scene = ed.sc = bpy.context.scene
s.cam = sc.camera
ed.a,ed.b = [next(o for o in sc.objects if o.type=='EMPTY' and o.name.startswith(role)) for role in ('Yuki','Rina')]
sc.cycles.device = 'CPU'
sc.cycles.adaptive_threshold = .011
sc.render.image_settings.file_format = 'PNG'
sc.render.resolution_percentage = 100
sc.render.use_persistent_data = True
ed.spin([0, 0], 18, True)
for person, x, z in [('Yuki', -18, 147.65), ('Rina', 18, 147.92)]:
    s.shot((x, -6.4, z), 0, 15.8, (1640, 745), elev=6)
    s.render(f'Review/Before/{person}-Eyes.png', 24)
