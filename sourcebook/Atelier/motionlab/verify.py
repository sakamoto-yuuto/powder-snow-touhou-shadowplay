"""Read back evaluated Blender geometry. No save or external data dependencies."""
import bpy
import json
import os
import time
from pathlib import Path
import numpy as np

base = Path(__file__).resolve().parent
print('verify PID',os.getpid(),bpy.app.version_string,flush=True)
t0 = time.perf_counter()
if not bpy.app.background or bpy.data.filepath:
    raise RuntimeError('Run with -b --factory-startup')
bpy.ops.wm.open_mainfile(filepath=str(base/'Grip.blend'),load_ui=False,use_scripts=False)
C = json.loads((base/'clip.json').read_text(encoding='utf-8'))
S = bpy.context.scene
rig,rod = S.objects['Flex'],S.objects['Rod']
R = C['rod']['radius']
ctr = np.array(rod.matrix_world.translation[:2])*10
assert np.max(np.abs(ctr-[C['rod']['x'],C['rod']['y']]))<1e-4
assert abs(rod.dimensions.x*5-R)<1e-4
assert len(rig.pose.bones)==12 and S.render.fps==60 and S.frame_end==90
obs = [S.objects[f['name']] for f in C['fingers']]
assert all(o.modifiers['Skin'].use_deform_preserve_volume for o in obs)
assert all(np.max(np.abs(np.array(o.matrix_world)-np.eye(4)))<1e-6 for o in obs)
fd = {}
for ob,f in zip(obs,C['fingers']):
    mesh = ob.data
    mesh.calc_loop_triangles()
    tri = np.empty(len(mesh.loop_triangles)*3,np.int32)
    mesh.loop_triangles.foreach_get('vertices',tri)
    n = int(ob['sides'])
    stations = np.array(ob['stations_mm'])
    bends = np.cumsum(f['lengths'][:2])
    region = np.searchsorted(bends,stations[tri.reshape(-1,3)//n].mean(axis=1))
    fd[ob.name] = n,tri.reshape(-1,3), region,[int(abs(stations-j).argmin()) for j in bends]


def cross(a,b):
    return a[...,0]*b[...,1]-a[...,1]*b[...,0]


def distance(verts,tris):
    # Projection along rod axis turns triangle to triangle, line, or point.
    v = verts[:,:2]-ctr
    a,b,c = [v[ids] for ids in tris.T]
    edges = ((a,b),(b,c),(c,a))
    signs = np.array([cross(x,y) for x,y in edges])
    inside = (signs.min(axis=0)>0) | (signs.max(axis=0)<0)
    d2 = np.full(len(tris),np.inf)
    for x,y in edges:
        e = y-x
        t = np.clip(-np.sum(x*e,axis=1)/np.maximum(np.sum(e*e,axis=1),1e-18),0,1)
        d2 = np.minimum(d2,np.sum((x+t[:,None]*e)**2,axis=1))
    d2[inside] = 0.
    return np.sqrt(d2)-R


def eval_mesh(ob,dg):
    ev = ob.evaluated_get(dg)
    v = np.empty(len(ev.data.vertices)*3,np.float32)
    ev.data.vertices.foreach_get('co',v)
    return v.reshape(-1,3).astype(np.float64)*10


comparison = {}
def run(dq, corrected=False):
    all_diff,hold_diff = 0.,0.
    for ob in obs:
        ob.modifiers['Skin'].use_deform_preserve_volume = dq
    min_d, min_sep, min_ratio, max_err, drift = 1e9,1e9,1e9,0.,0.
    ref = {}
    frames = []
    for step in range(181):
        S.frame_set(step//2,subframe=.5*(step%2))
        dg = bpy.context.evaluated_depsgraph_get()
        if step%2==0:
            arm = rig.evaluated_get(dg)
            for name,expected in zip(C['bones'],C['frames'][step//2]):
                actual = np.array(arm.pose.bones[name].rotation_quaternion)
                max_err = max(max_err,float(np.abs(actual-expected).max()))
        record = dict(t=step/2,clearance=[],thickness_ratio=[])
        last = 1e9
        for ob,f in zip(obs,C['fingers']):
            v = eval_mesh(ob,dg)
            if dq:
                comparison[step,ob.name] = v.copy()
            else:
                dev = float(np.linalg.norm(v-comparison[step,ob.name],axis=1).max())
                all_diff = max(all_diff,dev)
                if 60<=step<=120:
                    hold_diff = max(hold_diff,dev)
                if corrected:
                    keys=ob.data.shape_keys
                    assert len(keys.animation_data.drivers)==2
                    if step in (0,60,120,180):
                        expect = float(step in (60,120))
                        assert all(abs(k.value-expect)<1e-5 for k in list(keys.key_blocks)[1:])
            assert np.isfinite(v).all() and abs(v[:,2]).max()<rod.dimensions.z*5
            min_sep = min(min_sep, last-v[:,2].max())
            last = v[:,2].min()
            n,tri,region,bends = fd[ob.name]
            d = distance(v,tri)
            mins = [float(d[region==i].min()) for i in range(3)]
            record['clearance'].append(mins)
            min_d = min(min_d,min(mins))
            rings = v.reshape(-1,n,3)
            width = np.linalg.norm(rings[bends,0]-rings[bends,n//2],axis=1)/(2*f['radius'])
            record['thickness_ratio'].append(width.tolist())
            min_ratio = min(min_ratio,width.min())
            if step==60:
                ref[ob.name] = v
            if 60<=step<=120:
                drift = max(drift,np.linalg.norm(ref[ob.name]-v,axis=1).max())
            if step in (0,24,40,60):
                record.setdefault('sections',{})[ob.name] = rings[:,[0,n//2],:2].round(5).tolist()
        frames.append(record)
    return dict(max_to_DQ_mm=all_diff,hold_to_DQ_mm=hold_diff,min_gap_mm=float(min_d),min_axial_sep_mm=float(min_sep),
                min_thickness_ratio=float(min_ratio),max_quat_component_error=float(max_err),
                hold_vertex_max_mm=float(drift),frames=frames)


result = dict(blender=bpy.app.version_string,frames=181,triangles=sum(len(x[1]) for x in fd.values()),
              vertices=sum(len(ob.data.vertices) for ob in obs),rod_sagitta_mm=R*(1-np.cos(np.pi/128)))
for label,dq in [('DQ',True),('LBS',False)]:
    rec = result[label] = run(dq)
    print(label,{k:v for k,v in rec.items() if k!='frames'},flush=True)
    print('Hold gaps',rec['frames'][60]['clearance'],flush=True)
bpy.ops.wm.open_mainfile(filepath=str(base/'Corrected.blend'),load_ui=False,use_scripts=False)
S=bpy.context.scene
rig=S.objects['Flex']
rod=S.objects['Rod']
obs=[S.objects[f['name']] for f in C['fingers']]
assert all(not ob.modifiers['Skin'].use_deform_preserve_volume for ob in obs)
rec=result['Corrected']=run(False,True)
print('Corrected',{k:v for k,v in rec.items() if k!='frames'},flush=True)
result['seconds'] = time.perf_counter()-t0
(base/'verified.json').write_text(json.dumps(result),encoding='utf-8')
print('triangles',result['triangles'],'vertices',result['vertices'],'seconds',result['seconds'],flush=True)
for label in ['DQ','LBS','Corrected']:
    rec=result[label]
    assert rec['max_quat_component_error']<2e-6 and rec['hold_vertex_max_mm']<1e-4
assert result['DQ']['min_gap_mm']>.30 and result['DQ']['min_axial_sep_mm']>1.
assert result['DQ']['min_thickness_ratio']>.999 and result['LBS']['min_thickness_ratio']<.90
assert np.abs(np.array(result['DQ']['frames'][60]['clearance'])-C['rod']['gap']).max()<.02
rec=result['Corrected']
assert rec['min_gap_mm']>.30 and rec['hold_to_DQ_mm']<.001
assert rec['max_to_DQ_mm']<.20 and rec['min_thickness_ratio']>.97
print('PASS')
