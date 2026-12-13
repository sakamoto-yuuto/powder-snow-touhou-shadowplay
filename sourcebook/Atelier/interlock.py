"""World-space free hand proximity on the evaluated animation, index is zero based.
AABB is a lower bound. Triangles are tested directly for overlap. Distances
are bidirectional vertex-to-face samples, hence reported as estimates.
"""
import sys,time,json,os
from pathlib import Path
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE));sys.dont_write_bytecode=True
from directions import FRAMES
def emit(*a):
    s=time.strftime('%Y-%m-%dT%H:%M:%S%z')+' PID '+str(os.getpid())+' interlock '+' '.join(map(str,a))
    print(s,flush=True)
    with (BASE/'HANDOFF.md').open('a',encoding='utf8') as f:f.write(s+'\n')
def hands(sc):
    use={}
    for role,s in [('Y','.R'),('R','.L')]:
        use[role]=[o for o in sc.objects if (o.name==role+'.Hand'+s or
            (o.name.startswith(role+'.Nail.') and o.name.endswith(s)))]
        assert sc.objects[role+'.Hand'+s] in use[role]
    for o in sc.objects:
        for mod in o.modifiers:
            if mod.name.startswith('Plume') or (mod.type=='SUBSURF' and all(o not in w for w in use.values())):
                mod.show_viewport=False
    return use
def mesh_eval(objs,dg,table):
    points=[];tri=[];n=0
    for ob in objs:
        o=ob.evaluated_get(dg)
        m=o.data
        p=np.empty((len(m.vertices),3),'f4')
        m.vertices.foreach_get('co',p.ravel())
        a=np.array(o.matrix_world,'f4')
        p=p@a[:3,:3].T+a[:3,3]
        if ob.name not in table:
            m.calc_loop_triangles()
            indices=np.empty((len(m.loop_triangles),3),'i4')
            m.loop_triangles.foreach_get('vertices',indices.ravel())
            table[ob.name]=indices
        tri.append(table[ob.name]+n);points.append(p);n+=len(p)
    co=np.concatenate(points)
    return co,np.concatenate(tri),co.min(0),co.max(0)
def tree(v):return BVHTree.FromPolygons(v[0].tolist(),v[1].tolist(),all_triangles=True)
def measure(a,b,de):
    c,d=tree(a),tree(b)
    pairs=c.overlap(d)
    if pairs:return 0.,len(pairs),None
    low=np.inf;pt=None
    for m,n,t in ((a,b,d),(b,a,c)):
        p=m[0]
        x=np.linalg.norm(np.maximum(0.,np.maximum(n[2]-p,p-n[3])),axis=1)
        for j in np.argsort(x):
            if x[j]>low:break
            q,_,ix,l=t.find_nearest(p[j])
            if q is None:continue
            if l<low:low=l;pt=[p[j].tolist(),list(q)]
    return float(low),0,pt
def run():
    sc=bpy.context.scene
    tag=Path(bpy.data.filepath).stem
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    data=np.load(BASE/'score'/(tag+'.npz'))
    def row(r):return np.stack([data['actor_'+r+'_'+n]for n in ('thumb','index','middle','little','knuckle','forearm')],1)
    val=np.linalg.norm(row('Y')[:,:,None,:]-row('R')[:,None,:,:],axis=3).min((1,2))
    ids=range(FRAMES) if 'all'in args else np.nonzero((val<13.5)|((np.arange(FRAMES)>=4180)&(np.arange(FRAMES)<=4340)))[0]
    use=hands(sc);dg=bpy.context.evaluated_depsgraph_get()
    emit(tag,len(ids),'frames',str({k:[o.name for o in v]for k,v in use.items()}))
    samples=[];hits=[];worst=1e9;minimum=None;table={};rejected=[];begin=time.perf_counter()
    for j,i in enumerate(ids):
        i=int(i);sc.frame_set(i+1)
        a,b=[mesh_eval(use[k],dg,table)for k in 'YR']
        lower=np.linalg.norm(np.maximum(0.,np.maximum(a[2]-b[3],b[2]-a[3])))
        if lower>max(worst if worst<6. else 0.,3.6):
            rejected.append([i,float(lower)])
        else:
            de,n,pt=measure(a,b,lower)
            if de<worst:
                worst=de;minimum=dict(index=i,frame=i+1,cm=de,world=pt,triangles=n)
            if n:hits.append([i,n])
            samples.append([i,de])
        if j%500==499:emit(tag,j+1,'/',len(ids),'closest',round(worst,4),'collisions',len(hits))
    result=dict(tag=tag,mode='all' if len(ids)==FRAMES else 'near',tested=len(ids),aabb_rejected=len(rejected),pairs=len(samples),
        minimum=minimum,collisions=hits,triangles={k:len(t)for k,t in table.items()},minimum_rejected_lower_bound_cm=min((x[1]for x in rejected),default=None),
        method='BVH triangle overlap, closest sampled vertex to opposite surface, world cm. AABB broad phase.',samples=samples)
    (BASE/'evidence'/(tag+'-mesh-hands.json')).write_text(json.dumps(result,indent=1),'utf8')
    emit(tag,'complete',len(ids),'full',len(samples),'minimum',round(worst,5),'cm @',minimum['index'] if minimum else None,'hits',len(hits),'elapsed',round(time.perf_counter()-begin,2))
    if hits:raise Exception(str(hits[:5]))
if __name__=='__main__':run()
