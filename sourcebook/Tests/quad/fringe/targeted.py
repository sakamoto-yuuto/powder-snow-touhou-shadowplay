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

proj=bio.SurfaceProjector(T,max_dist=.06)
proj.calibrate(V,N)
R=q[free[q].any(axis=1)]
def jac(P):
    u=np.roll(P,-1,axis=1)-P
    v=np.roll(P,1,axis=1)-P
    area=np.cross(u,v)
    norm=area.sum(axis=1)
    norm/=np.maximum(np.linalg.norm(norm,axis=-1,keepdims=True),1.e-20)
    return (area*norm[:,None]).sum(axis=2)/(np.linalg.norm(u,axis=2)*np.linalg.norm(v,axis=2))
def attempt(margin,cap):
    U=V.copy()
    threshold=np.minimum(margin,np.maximum(.00017,.88*jac(V[R])))
    best=V.copy()
    log=[]
    for it in range(18):
        current=jac(U[R])
        active=np.where((current<threshold+.002).any(axis=1))[0]
        S=R[active]
        P=U[S]
        delta=threshold[active]-current[active]
        face_idx,corner_idx=np.where(delta>-.002)
        if delta.max()<=0:break
        gradient=np.zeros((len(face_idx),4,3))
        for k in range(4):
            for axis in range(3):
                inc=np.zeros_like(P)
                inc[:,k,axis]=1e-5
                gradient[:,k,axis]=((jac(P+inc)-jac(P-inc))/2.e-5)[face_idx,corner_idx]
        entries=S[face_idx]
        normals=N[entries]
        gradient-=normals*(gradient*normals).sum(axis=2,keepdims=True)
        gradient*=free[entries][:,:,None]
        g2=(gradient**2).sum(axis=(1,2))
        du=np.zeros_like(U)
        constraints=delta[face_idx,corner_idx]
        for sweep in range(9):
            for m in range(len(entries)):
                ids=entries[m]
                debt=constraints[m]-(du[ids]*gradient[m]).sum()
                if debt<=0 or g2[m]<1.e-12: continue
                du[ids]+=gradient[m]*(debt/g2[m])*.82
        move=np.where(np.linalg.norm(du,axis=1)>1.e-10)[0]
        proposal=U[move]+du[move]*.8
        offset=proposal-V[move]
        offset*=np.minimum(1,cap/np.maximum(np.linalg.norm(offset,axis=1,keepdims=True),1e-20))
        projected,ok=proj.project(V[move]+offset,N[move])
        U[move[ok]]=projected[ok].astype('f').astype('d')
        j=jac(U[R]).min(axis=1)
        log.append([it,int((j<0).sum()),float(j.min()),float(np.linalg.norm(U-V,axis=1).max()),int((~ok).sum())])
        if j.min()>jac(best[R]).min():best=U.copy()
        if j.min()>.00010:break
    return best,log
for label,m,c in [('minuscule',.003,.005),('gentle',.005,.016),('wide',.008,.04)]:
    W,h=attempt(m,c)
    report[label]=score(label,W)
    report[label]['history']=h
    mv=np.where(np.linalg.norm(W-V,axis=1)>0)[0]
    report[label]['surface_deviation_cm']=float(proj.nearest(W[mv])[1].max()) if len(mv) else 0
    np.savez(out/(label+'.npz'),vertex=mv,before=V[mv],after=W[mv])
    (out/'targeted.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
assert sha==hashlib.sha256(src.read_bytes()).hexdigest()
