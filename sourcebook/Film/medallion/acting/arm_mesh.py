"""Dense triangle test of the revealed elbow and forearm against clothing."""
from mathutils import Quaternion
from mathutils.bvhtree import BVHTree
from datetime import datetime
import numpy as np, json, os, sys, subprocess
from pathlib import Path
here=Path(__file__).resolve().parent
name=sys.argv[sys.argv.index('--')+1]
def log(msg):
    with (here/'HANDOFF.md').open('a',encoding='utf8') as h:
        print(datetime.now().astimezone().isoformat(timespec='seconds'),msg,file=h)
    print(msg,flush=True)
log(f"本机 CPU PID {os.getpid()} {subprocess.list2cmdline(sys.argv)}，日志 详情见本目录 arm-mesh 日志，勿停。")
q=dict(np.load(here/name))
results=dict(source=name)
args=sys.argv[sys.argv.index('--')+1:]
fast='fast' in args
full='full' in args
sample=next((int(v) for v in args if v.isdigit()),1)
window='window' in args
stamp=('-girl' if 'girl' in args else '')+('-window' if window else '')+('-all' if full else '')+('-s'+str(sample) if sample>1 else '')
for r in ('G' if (window or 'girl' in args) else ('B' if fast else 'BG')):
    data=dict(np.load(here.parent.parent/'summer'/'couture'/(r+'.npz')))
    rest=data['rest'].astype(float)
    inv=np.linalg.inv(rest)
    def group(names,cut=False):
        parts=[];faces=[];offset=0
        for i,mesh in enumerate(data['mesh_names']):
            if not mesh[4:].startswith(names):continue
            a,b=data['vert_offsets'][i:i+2]; u,v=data['tri_offsets'][i:i+2]
            ids=np.arange(a,b)
            tri=data['tris'][u:v].astype(int)
            if cut:
                elbow=rest[8 if mesh.endswith('.L') else 15,2,3]
                tri=tri[data['verts'][tri,2].max(1)<elbow+5.]
            parts.append(ids)
            faces.append(tri-a+offset)
            offset+=len(ids)
        faces=np.vstack(faces).tolist()
        ids=np.concatenate(parts)
        xyz=data['verts'][ids]
        bind=data['ids'][ids]
        weights=data['weights'][ids]
        work=[]
        for k in np.unique(bind):
            w=np.sum((bind==k)*weights,axis=1)
            ix=np.flatnonzero(w>0)
            if len(ix):
                work.append((k,ix,np.c_[xyz[ix],np.ones(len(ix))]*w[ix,None]))
        def tree(m):
            v=np.zeros_like(xyz,dtype=float)
            for k,ix,points in work:
                v[ix]+=points@m[k,:3].T
            if fast or sample>1:
                tree.v=v
                tree.faces=np.asarray(faces)
            return BVHTree.FromPolygons(v.tolist(),faces,all_triangles=True)
        return tree,len(faces)
    garment,n=group(('Henley · soft','Shorts','Dress','Waist ribbon'))
    forearm,f=group(('Arms.L','Arms.R'),True)
    results[r]=dict(triangles_clothes=n,triangles_forearms=f,n=0,crossings=[])
    for j,rot in enumerate(q[r.lower()]):
        t=(int(q['start_frame'])+j)/60.
        if j%sample or (window and not 426.88<=t<=427.91):continue
        if not full and not window:
            if r=='B' and not 432.25<=t<=435.5:continue
            if r=='G' and t>=425.75:continue
        if full and r=='G' and t>438.18:continue
        a=np.tile(np.eye(4),(58,1,1))
        a[:,:3,:3]=[np.array(Quaternion(v).normalized().to_matrix()) for v in rot]
        m=rest@a@inv
        for k,parent in enumerate(data['parents']):
            if parent>=0:m[k]=m[parent]@m[k]
        pairs=forearm(m).overlap(garment(m))
        status=results[r]
        status['n']+=1
        if pairs:
            status['crossings'].append([t,len(pairs)])
            if sample>1 or (fast and j%4==0):
                xyz=forearm.v[forearm.faces[np.asarray(pairs)[:,0]]].mean(1)+q[r.lower()+'_loc'][j]
                print(round(t,3),len(pairs),xyz.min(0).round(2),xyz.max(0).round(2))
        if status['n']%200==0:print(r,status['n'],len(status['crossings']),flush=True)
    log(f"PID {os.getpid()} {r} {status['n']} 帧，衣服 {n} 面、前臂 {f} 面，交线 {len(status['crossings'])} 帧。")
out=here/(Path(name).stem+stamp+('-arm-fast.json' if fast else '-arm-mesh.json'))
out.write_text(json.dumps(results,indent=2),encoding='utf8')
log(f"PID {os.getpid()} 写入 {out}，下一步复核。")
assert all(not results[r]['crossings'] for r in ('G' if (window or 'girl' in args) else ('B' if fast else 'BG')))
