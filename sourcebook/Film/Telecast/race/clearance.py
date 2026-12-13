"""Blender BVH checks of the skirt edge against feet and hands. No scene writes."""
from pathlib import Path
from mathutils.bvhtree import BVHTree
import numpy as np
import json,sys,os

HERE=Path(__file__).resolve().parent
arg=sys.argv[sys.argv.index('--')+1:]
step=int(arg[1]) if len(arg)>1 else 1
with np.load(HERE/'G-check.npz') as a: times,poses=a['time'],a['skin']
with np.load(HERE.parents[1]/'summer/couture/G.npz') as m:model=dict(m)
print('CPU',os.getpid(),flush=True)


def geometry(parts):
    poly=[]
    vert=[]
    groups=[]
    ih=0
    for i in parts:
        j,k=model['vert_offsets'][i:i+2]
        u,v=model['tri_offsets'][i:i+2]
        w,ids=model['weights'][j:k],model['ids'][j:k]
        verts=model['verts'][j:k]
        poly.extend((model['tris'][u:v]-np.uint32(j)+ih).tolist())
        for bone in np.unique(ids):
            weight=np.sum(w*(ids==bone),axis=1)
            use=np.flatnonzero(weight>0)
            if len(use):groups.append((bone,use+ih,np.c_[verts[use],np.ones(len(use))]*weight[use,None]))
        ih+=len(verts)
    def xyz(p):
        v=np.zeros((ih,3))
        for bone,use,points in groups:v[use]+=points@p[bone,:3].T
        return v
    def bvh(v):return BVHTree.FromPolygons(v.tolist(),poly,all_triangles=True)
    return xyz,bvh


dress=geometry([54,55])
left=geometry([42,43,44,45,46,65,66,67])
right=geometry([49,50,51,52,53,68,69,70])
handl=geometry([30])
handr=geometry([36])
pieces=[('sock.L',left),('sock.R',right),('hand.L',handl),('hand.R',handr)]
issues=[]
counts={name:0 for name,_ in pieces}
for i in range(0,len(times),step):
    p=poses[i].copy()
    p=np.linalg.inv(p[24].astype(float))@p
    q=dress[0](p)
    low,high=q.min(0),q.max(0)
    bv=None
    for name,(xyz,bvh) in pieces:
        if name.startswith('hand') and 'hands' not in arg:continue
        v=xyz(p)
        if np.any(v.min(0)>high) or np.any(v.max(0)<low):continue
        
        # Upper skirt narrows quickly. Reject hands beyond the current cloth
        # bounds for all heights reachable by that hand before building a BVH.
        if name.startswith("hand"):
            bottom=v[:,2].min()
            section=q[q[:,2]>bottom-3.]
            if len(section) and (np.any(section.max(0)<v.min(0)) or np.any(section.min(0)>v.max(0))):continue
            near=np.linalg.norm(v[:,:2],axis=1).min()
            if len(section) and near>np.linalg.norm(section[:,:2],axis=1).max()+.4:continue
        if bv is None:bv=dress[1](q)
        counts[name]+=1
        hits=bv.overlap(bvh(v))
        if hits: issues.append((float(times[i]),name,len(hits)))
    if i%(100*step)==0:print('frame',i,'tests',counts,'hits',len(issues),flush=True)
record=dict(samples=len(times[::step]),bvh_tests=counts,hits=len(issues),frames=issues)
print('done',record['samples'],counts,'hits',len(issues),issues[:16],flush=True)
(HERE/(arg[0]+'-extra.json')).write_text(json.dumps(record),encoding='utf8')
