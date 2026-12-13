from pathlib import Path
import os,sys,bpy,json,hashlib
from mathutils import Vector
sys.dont_write_bytecode=True
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base.parent))
from fingers.pattern import makepoint,frame
path=base.parent/'fingers'/'Vocal.blend'
print('capture',os.getpid(),bpy.app.version_string,flush=True)
assert bpy.app.background and not bpy.data.filepath
bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
sc=bpy.context.scene
sc.frame_set(78)
act=sc.objects['Y.Fingers.L']
grip=sc.objects['Vocal / grip origin']
pos=act.matrix_world.inverted()@grip.matrix_world.translation
assert (pos-makepoint(1)(7.64,0,-2.748)).length<1.e-5
q={b.name:list(b.rotation_quaternion) for b in act.pose.bones}
assert len(q)==20
record=dict(source='../fingers/Vocal.blend',sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
            frame=78,grip_cm=list(pos),rotation_wxyz=q)
(base/'grip.json').write_text(json.dumps(record,indent=2),encoding='utf8')
print(len(q),'bones world grip',pos,record['sha256'],flush=True)
