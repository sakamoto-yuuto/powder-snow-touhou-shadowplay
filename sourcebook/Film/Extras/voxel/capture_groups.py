"""Offline read-back of the film assets. Nothing is saved into either source."""
import json,sys,os
from pathlib import Path
import bpy
import numpy as np
here=Path(__file__).resolve().parent
male=here.parent.parent/'male'
print('PID',os.getpid(),bpy.app.version_string,flush=True)
def obj(path,label):
    with bpy.data.libraries.load(str(male/path),link=False) as (src,dst):
        assert label in src.objects,(label,src.objects)
        dst.objects=[label]
    return dst.objects[0]
def verts(ob):
    a=np.empty((len(ob.data.vertices),3),dtype='f4')
    ob.data.vertices.foreach_get('co',a.ravel())
    return a
actor=obj('T.blend','RETOPO')
raw=obj('Volume.blend','T.Volume')
with np.load(male/'T.npz') as source:
    assert np.array_equal(verts(actor),source['verts'])
    tri=np.empty((len(actor.data.loop_triangles),3),dtype='i4')
    actor.data.loop_triangles.foreach_get('vertices',tri.ravel())
    assert np.array_equal(tri,source['tris'])
    assert len(actor.data.polygons)*2==len(tri)==219016
with np.load(male/'Volume.npz') as f:
    assert int(raw['filled_cells'])==np.count_nonzero(f['occupancy'])==1176968
    cells=(verts(raw)-f['corner'])/float(f['step_cm'])
    assert np.max(np.abs(cells-np.round(cells)))<.0001
    occupied=f['occupancy']>0
    ext=sum(int(np.count_nonzero(occupied&~np.roll(occupied,d,i))) for i in range(3) for d in (-1,1))
    assert ext==len(raw.data.polygons)==156528
names={g.index:g.name for g in actor.vertex_groups if g.name.startswith(('LOOP_','ARC_'))}
groups={k:[] for k in names.values()}
for v in actor.data.vertices:
    for g in v.groups:
        if g.group in names and g.weight>.5:groups[names[g.group]].append(v.index)
assert len(groups)==65
edge_idx=np.empty((len(actor.data.edges),2),dtype='i4')
actor.data.edges.foreach_get('vertices',edge_idx.ravel())
manifest={}
for k,ls in groups.items():
    active=np.zeros(len(actor.data.vertices),bool)
    active[ls]=True
    edge=edge_idx[active[edge_idx].all(1)]
    assert len(edge)==len(ls)-(1 if k.startswith('ARC_') else 0)
    manifest[k]=edge.tolist()
(here/'control-edges.json').write_text(json.dumps(manifest,indent=None),encoding='utf-8')
print('EXACT',len(raw.data.polygons),'external vox faces',len(tri)//2,'quads',len(groups),'control groups',sum(map(len,manifest.values())),'control edges',flush=True)
