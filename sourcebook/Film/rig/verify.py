"""Reload both files, compare display geometry, centres, weights and external matrix LBS."""
import sys,hashlib,json,time
from pathlib import Path
import numpy as np,bpy
home=Path(__file__).resolve().parent
sys.path.insert(0,str(home))
sys.dont_write_bytecode=True
from test_poses import exercise,probes
from capture import source,sha
summary={'sha256':sha}
def out(*a):print(*a,flush=True)
def xyz(m):
    p=np.empty((len(m.vertices),3),'f4')
    m.vertices.foreach_get('co',p.ravel())
    return p
def get_np(r):
    with np.load(home/f'{r}.npz') as f:return dict(f)
def maximum(diff):return float(np.sqrt((diff*diff).sum(axis=-1)).max())
def check_source():
    assert hashlib.sha256(source.read_bytes()).hexdigest().upper()==sha
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
    dg=bpy.context.evaluated_depsgraph_get()
    mats={}
    for r in 'YR':
        d=get_np(r); worst=0.
        for i,n in enumerate(d['mesh_names']):
            o=bpy.data.objects[n]
            e=o.evaluated_get(dg);m=e.to_mesh()
            a,b=d['vert_offsets'][i:i+2]
            x=xyz(m)
            mat=np.linalg.inv(np.array(o.parent.matrix_world))@np.array(e.matrix_world)
            p=x@mat[:3,:3].T+mat[:3,3]
            worst=max(worst,maximum(d['verts'][a:b]-p))
            mats[n]=([s.material.name for s in o.material_slots],[(v.name,v.domain,v.data_type) for v in m.color_attributes])
            e.to_mesh_clear()
        summary[r]={'source_cm':worst,'verts':len(d['verts']),'tris':len(d['tris']),'meshes':len(d['mesh_names'])}
        out(r,summary[r])
        assert worst<.00008
    return mats
def read_vertices(d,check=False):
    dg=bpy.context.evaluated_depsgraph_get()
    actual=np.empty_like(d['verts'])
    for i,n in enumerate(d['mesh_names']):
        o=bpy.data.objects[n]
        if check:
            assert len(o.modifiers)==1
            m=o.modifiers[0]
            assert m.type=='ARMATURE' and m.object==o.parent and not m.use_deform_preserve_volume and not m.use_bone_envelopes
            assert len(o.constraints)==0 and np.max(abs(np.asarray(o.matrix_local)-np.eye(4)))<1.e-6
            assert materials[n]==([s.material.name for s in o.material_slots],[(v.name,v.domain,v.data_type) for v in o.data.color_attributes]),(n,materials[n],list(o.data.color_attributes))
        a,b=d['vert_offsets'][i:i+2]
        actual[a:b]=xyz(o.evaluated_get(dg).data)
    return actual
def matrices(d,arm):
    names=d['bone_names']
    rest=d['rest'].astype('f8')
    invrest=np.linalg.inv(rest)
    basis=np.array([arm.pose.bones[n].matrix_basis for n in names])
    pose=np.zeros_like(rest)
    for i,parent in enumerate(d['parents']):
        pose[i]=(pose[parent]@invrest[parent]@rest[i] if parent>=0 else rest[i])@basis[i]
    bpy_pose=np.array([arm.pose.bones[n].matrix for n in names])
    return pose@invrest, float(abs(pose-bpy_pose).max())
def skin(d,mats):
    p=d['verts'].astype('f8')
    out=np.zeros_like(p)
    for j in range(4):
        ix=np.where(d['weights'][:,j]>0)[0]
        bones=mats[d['ids'][ix,j]]
        out[ix]+=(np.einsum('ijk,ik->ij',bones[:,:3,:3],p[ix])+bones[:,:3,3])*d['weights'][ix,j,None]
    return out
materials=check_source()
bpy.ops.wm.open_mainfile(filepath=str(home/'Rig.blend'),load_ui=False,use_scripts=False)
assert len([o for o in bpy.context.scene.objects if o.type=='ARMATURE'])==2
for r in 'YR':
    d=get_np(r);arm=bpy.data.objects[r+'.Rig']
    rest=np.array([arm.data.bones[n].matrix_local for n in d['bone_names']])
    assert np.array_equal(rest,d['rest'])
    assert not any(b.constraints for b in arm.pose.bones)
    assert max(abs(d['weights'].sum(axis=1)-1))<1e-6
    assert np.min(d['weights'])>=0
    assert np.array_equal(np.unique(d['ids'][d['weights']>0]),np.arange(1,len(rest)))
    count=0
    for i,name in enumerate(d['mesh_names']):
        obj=bpy.data.objects[name]
        start,stop=d['vert_offsets'][i:i+2]
        lookup={v.index:list(d['bone_names']).index(v.name) for v in obj.vertex_groups}
        ids=d['ids'][start:stop].tolist()
        weights=d['weights'][start:stop].tolist()
        for v,gids,gvals in zip(obj.data.vertices,ids,weights):
            stored={lookup[g.group]:g.weight for g in v.groups}
            expected={k:w for k,w in zip(gids,gvals) if w>0}
            assert len(stored)>0 and len(stored)<=4 and stored==expected,(obj.name,v.index,stored,expected)
            count+=1
    assert count==len(d['verts'])
    assert not arm.animation_data and not any(o.animation_data for o in arm.children)
    summary[r]['weights_exact']=count
    out('verified exact weights',r,count)
    for label in ['still',*probes]:
        exercise(arm,label)
        bpy.context.view_layer.update()
        posed=read_vertices(d,label=='still')
        mats,dm=matrices(d,arm)
        err=maximum(posed-skin(d,mats))
        report={'matrix_delta':dm,'lbs_cm':err}
        if label=='still':report['rest_cm']=maximum(posed-d['verts'])

        summary[r][label]=report
        out(r,label,report)
        assert dm<.0003 and err<.0004
        if label=='still':assert report['rest_cm']<.0002
    exercise(arm,'still')
(home/'verification.json').write_text(json.dumps(summary,indent=2),encoding='utf8')
out('PASS')
