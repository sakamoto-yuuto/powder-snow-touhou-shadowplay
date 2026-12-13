"""Run in background Blender, no scene edits. Test cloth against both legs."""
from pathlib import Path
import json, os, sys
from mathutils.bvhtree import BVHTree
import numpy as np

HERE=Path(__file__).resolve().parent
arg=sys.argv[sys.argv.index('--')+1:]
step=int(arg[1]) if len(arg)>1 else 1
with np.load(HERE/"G-check.npz") as a: times,poses=a['time'],a['skin']
with np.load(HERE.parents[1]/"summer/couture/G.npz") as a: model=dict(a)
print("pid",os.getpid(),flush=True)
def item(name):
    i=list(model['mesh_names']).index("G · "+name)
    j,k=model['vert_offsets'][i:i+2]
    u,v=model['tri_offsets'][i:i+2]
    w,ids=model['weights'][j:k],model['ids'][j:k]
    verts=model['verts'][j:k]
    polys=(model['tris'][u:v]-np.uint32(j)).tolist()
    pieces=[]
    for bone in np.unique(ids):
        weight=np.sum(w*(ids==bone),axis=1)
        use=np.flatnonzero(weight>0)
        if len(use):pieces.append((bone,use,np.c_[verts[use],np.ones(len(use))]*weight[use,None]))
    def mesh(p):
        xyz=np.zeros(verts.shape)
        for bone,use,points in pieces: xyz[use]+=points@p[bone,:3].T
        return BVHTree.FromPolygons(xyz.tolist(),polys,all_triangles=True)
    return mesh
cloth=item("Dress · gathered lawn")
left=item("Legs.L")
right=item("Legs.R")
def alternative(p,angle):
    base=p[24]@model['rest'][24]
    c,s=np.cos(np.deg2rad(angle)),np.sin(np.deg2rad(angle))
    delta=base@np.array([[1.,0.,0.,0.],[0.,c,-s,0.],[0.,s,c,0.],[0.,0.,0.,1.]])@np.linalg.inv(base)
    q=p.copy()
    q[24:26]=delta@q[24:26]
    return q

if 'fit' in arg:
    for t in [431.20,432.05,432.1,433.2,434.05,434.30,438.90,444.80,445.54,445.60]:
        i=np.argmin(abs(times-t))
        p=poses[i].copy()
        p[:,:3,3]-=p[0,:3,3][None,:]
        legs=(left(p),right(p))
        angles=np.arange(-20,23,2)
        values=[]
        for angle in angles:
            tree=cloth(alternative(p,angle))
            pairs=[tree.overlap(leg) for leg in legs]
            values.append(sum(len(v) for v in pairs))
            if angle==0:
                for li,u in zip((41,48),pairs):
                    if len(u)==0:continue
                    j,k=model['tri_offsets'][li:li+2]
                    ids=model['tris'][j:k][[row[1] for row in u],0]
                    verts=model['verts'][ids]
                    print('limb',li,'z range',verts[:,2].min(),verts[:,2].max(), 'mean',np.mean(verts,axis=0))
        print('time',t,'clear',angles[np.array(values)==0].tolist(),'profile',values,flush=True)
    sys.exit(0)

issues=[]
for i in range(0,len(times),step):
    p=poses[i].copy()
    p[:,:3,3]-=p[0,:3,3][None,:]
    tree=cloth(p)
    pairs=[tree.overlap(leg(p)) for leg in (left,right)]
    a,b=[len(z) for z in pairs]
    if max(a,b) and 'detail' in arg:
        j,k=model['tri_offsets'][54:56]
        ids=model['tris'][j:k]-model['vert_offsets'][54]
        print(round(times[i],3), [tuple(np.round(np.median(np.stack([q//160,q%160]),axis=1)).astype(int).tolist()) if len(u) else () for u in pairs for q in [ids[[z[0] for z in u],0]]])
    if max(a,b): issues.append([float(times[i]),a,b])
    if i%(step*100)==0:print(i,round(times[i],4),len(issues),flush=True)
record=dict(count=len(times[::step]),stride=step,hits=len(issues),frames=issues)
print('tested',record['count'],'hits',len(issues),'first',issues[:6],flush=True)
(HERE/(arg[0]+"-shell.json")).write_text(json.dumps(record),encoding="utf8")
