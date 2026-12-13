"""V16. Read one mesh from the library into an unsaved, isolated scene."""
import bpy,bmesh,sys,json,hashlib
from pathlib import Path
import numpy as np
out=Path(__file__).resolve().parent
root=out.parents[2]
src=root/'Powder Snow.blend'
sys.dont_write_bytecode=True
sys.path.insert(0,str(out.parent/'quad-retopology'/'scripts'))
import retopo_loops as lp,retopo_metrics as mt,retopo_core as core,blender_io as bio
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.cycles.device='CPU'
sha=hashlib.sha256(src.read_bytes()).hexdigest()
with bpy.data.libraries.load(str(src),link=False) as (a,b):
    names=[n for n in a.objects if 'central wave' in n.lower()]
    print('Imported name candidates',names,flush=True)
    assert len(names)==1,[n for n in a.objects if 'Forelock' in n]
    b.objects=names
source=b.objects[0]
o=bpy.data.objects.new("Fringe_V16",source.data.copy())
bpy.context.collection.objects.link(o)
bpy.context.view_layer.objects.active=o
o.select_set(True)
assert len(o.data.vertices)==57*312 and not source.modifiers
V,F,E=bio.mesh_arrays(o.data)
N=core.vertex_normals(V,F)
Q=[f for f in F if len(f)==4]
qf=core.quad_fields(V,Q)
q=np.array(Q)

import retopo_optimize as opt
from mathutils.bvhtree import BVHTree
T=bpy.data.objects.new('TargetOnly',source.data.copy())
bpy.context.scene.collection.objects.link(T)
bpy.context.view_layer.update()
orig=qf['sj_min']
neg=orig<0
assert neg.sum()==38
I=np.arange(len(V))
lock=((I//312)<=6)|((I//312)>=56)|np.isin(I%312,[0,36,84,132,156,180,228,276])
zone=np.zeros(len(I),bool)
zone[np.unique(q[neg])]=True
for _ in range(2): zone[np.unique(q[zone[q].any(axis=1)])]=True
free=zone & ~lock
o.vertex_groups.new(name='LOCK').add(np.where(lock)[0].tolist(),1.,'REPLACE')
o.vertex_groups.new(name='RG_bad').add(np.where(zone)[0].tolist(),1.,'REPLACE')
def score(label,W):
    delta=np.linalg.norm(W-V,axis=1)
    assert (delta[~free]==0).all()
    vals=core.quad_fields(W,q)['sj_min']
    bvh=BVHTree.FromPolygons(W,F)
    pairs=[(i,j) for i,j in bvh.overlap(bvh) if i<j and not set(F[i]).intersection(F[j])]
    ret=dict(name=label,negative=int((vals<0).sum()),new_negative=int(((vals<0)&~neg).sum()),sj_min=float(vals.min()),sj05=float(np.percentile(vals,5)),moved=int((delta>0).sum()),max_cm=float(delta.max()),fixed_cm=float(delta[~free].max()),contacts=len(pairs),negative_ids=np.where(vals<0)[0].tolist())
    print(label,{k:v for k,v in ret.items() if k!='negative_ids'},flush=True)
    return ret
report={'sha256':sha,'free':int(free.sum()),'lock':int(lock.sum()),'before':score('before',V)}
hist=opt.run(o.name,T.name,iters=6,label='factory',regions=['RG_bad'],boundary='pin',snapshot=True,save=False,log=str(out/'fair-history.json'))
W,F2,E2=bio.mesh_arrays(o.data)
assert F==F2 and len(E)==len(E2)
report['skill']=score('skill',W)
(out/'trial.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
np.savez(out/'base.npz',V=V,q=q,free=free,N=N)
assert sha==hashlib.sha256(src.read_bytes()).hexdigest()
