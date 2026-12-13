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
row=np.min(q//312,axis=1)
stats={'source_sha256':sha,'name':source.name,'blender':bpy.app.version_string,
       'mesh':[len(V),len(E),len(F)],'arcs':{},'bands':{},'native':{},'exceptional_faces':[]}
print('Actual mesh',stats,flush=True)
for i,f in enumerate(F):
    if len(f)!=4:
        stats['exceptional_faces'].append([i,len(f),list(map(int,f[:4])),V[f].mean(0).tolist()])
def mark(n,ids):
    o.vertex_groups.new(name=n).add(list(map(int,ids)),1.,'REPLACE')
paths={}
for col,label in [(36,'left'),(84,'main'),(132,'right')]:
    ids=np.arange(57)*312+col
    name='ARC_'+label
    paths[name]=ids
    mark(name,ids)
    st=core.build_path_stencils([(ids.tolist(),False)])
    fl=core.path_flow_fields(V,N,st)
    lengths=np.linalg.norm(np.diff(V[ids],axis=0),axis=1)
    stats['arcs'][label]=dict(start=V[ids[0]].tolist(),end=V[ids[-1]].tolist(),length=float(lengths.sum()),hf95=float(np.percentile(np.degrees(fl['hf']),95)),hfmax=float(np.degrees(fl['hf']).max()),dturn95=float(np.nanpercentile(np.degrees(fl['dturn']),95)),spacing95=float(np.percentile(fl['ratio'],95)),zigzags=int(fl['zig'].sum()))
for number in (8,28,48):
    name='LOOP_row'+str(number)
    paths[name]=number*312+np.arange(312)
    mark(name,paths[name])
for a,b in [(0,8),(8,28),(28,48),(48,56),(56,57)]:
    keep=(row>=a)&(row<b)
    stats['bands'][str(a)+'-'+str(b)]=dict(count=int(keep.sum()),sj05=float(np.percentile(qf['sj_min'][keep],5)),sj_negative=int((qf['sj_min'][keep]<0).sum()),aspect95=float(np.percentile(qf['aspect'][keep],95)),angle_dev95=float(np.percentile(qf['angle_dev'][keep],95)))
for label,ids in paths.items():
    tests=[]
    for k in [2,len(ids)//2,len(ids)-4]:
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_mode(type='EDGE')
        bpy.ops.mesh.select_all(action='DESELECT')
        bm=bmesh.from_edit_mesh(o.data)
        bm.verts.ensure_lookup_table()
        e=bm.edges.get((bm.verts[int(ids[k])],bm.verts[int(ids[k+1])]))
        assert e is not None
        e.select_set(True)
        bmesh.update_edit_mesh(o.data)
        r=bpy.ops.mesh.select_edge_loop_multi()
        selected={tuple(sorted(v.index for v in e.verts)) for e in bm.edges if e.select}
        expected={tuple(sorted((int(a),int(b)))) for a,b in zip(ids,ids[1:])}
        if label.startswith('LOOP'): expected.add((int(ids[0]),int(ids[-1])))
        tests.append(dict(seed=[int(ids[k]),int(ids[k+1])],selected=len(selected),missing=len(expected-selected),additional=len(selected-expected)))
        bpy.ops.object.mode_set(mode='OBJECT')
    stats['native'][label]=tests

# Directional samples deliberately stop before turning through the razor-thin rim.
stats['directions']={}
for label,seq in [('front_long',[((np.arange(57)*312+j).tolist(),False) for j in range(1,156)]),
                  ('back_long',[((np.arange(57)*312+j).tolist(),False) for j in range(157,312)]),
                  ('cross_sections',[((i*312+np.arange(312)).tolist(),True) for i in range(1,56)])]:
    fields=core.path_flow_fields(V,N,core.build_path_stencils(seq))
    stats['directions'][label]=dict(paths=len(seq),hf95=float(np.percentile(np.degrees(fields['hf']),95)),dturn95=float(np.nanpercentile(np.degrees(fields['dturn']),95)),spacing95=float(np.percentile(fields['ratio'],95)))
quad_idx=[i for i,face in enumerate(F) if len(face)==4]
stats['negative_jacobian']=[dict(face=quad_idx[k],row=int(row[k]),column=int(q[k].min()%312),sj=float(qf['sj_min'][k])) for k in np.where(qf['sj_min']<0)[0]]
print('Directions',stats['directions'],flush=True)
(out/'detail.json').write_text(json.dumps(stats,indent=2),encoding='utf-8')
loops=lp.run(o.name,groups=['LOOP_*'],arcs=['ARC_*'],borders=True,mesh_mode='base',save=False,out=str(out/'loops'))
metrics=mt.run(o.name,mesh_mode='base',subd=0,qa_object=False,save=False,out=str(out/'metrics'))
print('loops passed',loops['passed'],'metrics passed',metrics['passed'],flush=True)
assert hashlib.sha256(src.read_bytes()).hexdigest()==sha
