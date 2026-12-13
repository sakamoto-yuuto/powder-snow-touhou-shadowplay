"""Read-only Blender mesh audit. All film times are in seconds."""
from pathlib import Path
from mathutils.bvhtree import BVHTree
import numpy as np
from collections import Counter
import datetime,sys,os,json
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from tailor import cap,hair_vertices,hair_triangles,COUNT,RINGS,SIDES
tag,step,roles=sys.argv[sys.argv.index('--')+1:]
step=int(step)
def note(msg):
    with (here/'HANDOFF.md').open('a',encoding='utf8') as f:
        print(datetime.datetime.now().astimezone().isoformat(),msg,file=f)
    print(msg,flush=True)
def mesh(points,faces):
    return BVHTree.FromPolygons(points.tolist(),faces,all_triangles=True)
def det(t,i,pts,a,b):
    return (pts[:,i].max()>=a[i] and pts[:,i].min()<=b[i])
def component(model,k):
    a,b=model['vert_offsets'][k:k+2];c,d=model['tri_offsets'][k:k+2]
    tris=(model['tris'][c:d]-a).astype('i4')
    v=model['verts'][a:b]
    name=str(model['mesh_names'][k])
    bones=model['ids'][a:b]
    weights=model['weights'][a:b]
    pieces=[]
    for j in np.unique(bones):
        w=np.sum(weights*(bones==j),axis=1)
        use=np.flatnonzero(w>0)
        if not len(use):continue
        pieces.append((j,use,np.c_[v[use],np.ones(len(use))]*w[use,None]))
    if len(pieces)==1:
        j=pieces[0][0];faces=tris.tolist();base=mesh(v,faces)
        def overlap(skin,q,bound,space):
            m=skin[j]
            local=(q-m[:3,3])@m[:3,:3]
            if (local.min(0)>v.max(0)).any() or (local.max(0)<v.min(0)).any():return []
            return mesh(local,space[0]).overlap(base)
    else:
        faces=tris.tolist()
        def overlap(skin,q,bound,space):
            out=np.zeros(v.shape)
            for j,ids,xyz in pieces:out[ids]+=xyz@skin[j,:3].T
            if (out.min(0)>bound[1]).any() or (out.max(0)<bound[0]).any():return []
            if len(v)>8000:
                # Safe triangle interval reject, followed by precise BVH.
                p=out[tris]
                valid=((p.min(1)<=bound[1])&(p.max(1)>=bound[0])).all(1)
                if not valid.any():return []
                inds,sub=np.unique(tris[valid].ravel(),return_inverse=True)
                other=mesh(out[inds],sub.reshape(-1,3).tolist())
            else:other=mesh(out,faces)
            return space[1].overlap(other)
    return name,overlap

for role in roles:
    with np.load(here.parent/f'race/{role}-check.npz') as f: ts=f['time']; skins=f['skin'].astype(float)
    with np.load(here.parents[1]/f'summer/couture/{role}.npz') as model:
        data={k:model[k] for k in model.files}
    if role=='G':
        with np.load(here/'wind.npz') as f:guides=f['guide'];assert np.array_equal(ts,f['time'])
        parts=[0,7,19,30,36,37,38,39,40,47,54,56,57,58,59,60,61,62,63,64]
        root=3
        tri=hair_triangles()
    else:
        parts=[0,7,19,30,36,37,38,39,45,46,56,57]
        root=5
        tri=cap()['tris']
    items=[component(data,j) for j in parts]
    triangles=tri.tolist()
    note(f'PID{os.getpid()} Blender -t 1 -b --factory-startup -P bvh.py -- {tag} {step} {role} · 日志 {tag}-bvh.log；检查 {len(parts)} 组。下步收集交线。')
    issues=[];by_part=Counter()
    for k in range(0,len(ts),step):
        skin=np.linalg.inv(skins[k,root])@skins[k]
        points=hair_vertices(guides[k]) if role=='G' else cap()['verts']
        bounds=points.min(0),points.max(0)
        space=triangles,mesh(points,triangles)
        for name,overlap in items:
            cross=overlap(skin,points,bounds,space)
            if cross:
                by_part[name]+=1
                vis=tri[[x for x,y in cross],0]
                sections=[]
                if role=='G':
                    for s in np.unique(vis//(RINGS*SIDES)):
                        rings=vis[vis//(RINGS*SIDES)==s]//SIDES%RINGS
                        sections.append([int(s),int(rings.min()),int(rings.max())])
                issues.append([round(float(ts[k]),5),name,len(cross),sections])
        if (k//step)%150==0:print(role,k,by_part,flush=True)
    dest=here/f'{tag}-{role}.json'
    dest.write_text(json.dumps(dict(sampled=len(ts[::step]),min_t=float(ts[0]),max_t=float(ts[-1]),parts=[i[0] for i in items],by_part=by_part,incidents=issues),ensure_ascii=False),encoding='utf-8')
    note(f'{dest} 为 {len(ts[::step])} 帧，{len(issues)} 处相交 {by_part}，下步分析处理。')
note('BVH 检验已结束，即将退出。')
