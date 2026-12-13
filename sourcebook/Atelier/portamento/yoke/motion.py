"""Independent BVH comparison of local StageE mesh deformation. Reads only."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from inspect_fit import *

class Piece:
    def __init__(self,ob,dg,ref):
        self.name=ob.name
        self.group=ob.get('section')
        self.p,self.t=geo(ob,dg,ref)
        self.low=self.p.min(0)
        self.high=self.p.max(0)
    def clip(self,lo,hi):
        p,t=self.p,self.t
        flags=np.zeros(len(p),'u1')
        for j in range(3):
            if self.low[j]<lo[j]:flags|=(p[:,j]<lo[j]).astype('u1')<<(2*j)
            if self.high[j]>hi[j]:flags|=(p[:,j]>hi[j]).astype('u1')<<(2*j+1)
        return t[(flags[t[:,0]]&flags[t[:,1]]&flags[t[:,2]])==0]

def bvh(p,t):
    used=np.zeros(len(p),bool)
    used[t.ravel()]=True
    ids=np.cumsum(used)-1
    return BVHTree.FromPolygons(p[used].tolist(),ids[t].tolist(),all_triangles=True)

def collide(x,y,record):
    lo=np.maximum(x.low,y.low)
    hi=np.minimum(x.high,y.high)
    if (hi<lo).any():return
    low=lo.copy()
    high=hi.copy()
    low[2]=max(low[2],101.)
    high[2]=min(high[2],141.)
    if low[2]>=high[2]:return
    b=y.clip(low,high)
    if len(b)==0:return
    lo=np.maximum(low,y.p[b].min((0,1)))
    hi=np.minimum(high,y.p[b].max((0,1)))
    a=x.clip(lo,hi)
    if len(a)==0:return
    lo=np.maximum(lo,x.p[a].min((0,1)))
    hi=np.minimum(hi,x.p[a].max((0,1)))
    b=y.clip(lo,hi)
    if len(b)==0:return
    record['checks']+=1
    hits=bvh(x.p,a).overlap(bvh(y.p,b))
    if not hits:return
    p=x.p[a[[i for i,j in hits]]]
    q=y.p[b[[j for i,j in hits]]]
    z=np.minimum(p[:,:,2].mean(1),q[:,:,2].mean(1))
    return [len(hits),float(round(z.min(),2)),float(round(z.max(),2))]

def selftest(x):
    t=x.clip([-40.,-25.,101.],[40.,25.,140.])
    tree=bvh(x.p,t)
    pairs=tree.overlap(tree)
    bad=[(i,j) for i,j in pairs if i<j and not set(t[i]).intersection(t[j])]
    return len(bad)

def sample(role,objects,f,h,full=False):
    sc=bpy.context.scene
    sc.frame_set(int(f))
    yoke.attach(role,objects,h)
    dg=refresh()
    ref=refmap(role,dg)
    targets=[o for o,_ in yoke._targets(role,objects)]
    rigged=[o for o in targets if not ('.Blade.' in o.name or '.Clavicle.' in o.name or '.Tack.' in o.name)]
    record={'frame':f,'height':h,'role':role,'checks':0,'contact':{},'free':{},'self':{}}
    changes={o:Piece(o,dg,ref) for o in rigged}
    skin=next(b for o,b in changes.items() if '.Port.Yoke' in o.name)
    for o,x in changes.items():
        if x==skin or (full and '.Puff.' in x.name):
            record['self'][o.name]=selftest(x)
        if x==skin or not full:continue
        v=collide(x,skin,record)
        if v:record['contact'][x.name]=v
    for ob in objects:
        if ob.type!='MESH' or ob in targets or ob.hide_render:continue
        if ob.get('section') not in ('hair','fingers','solo') and '.Ear.' not in ob.name:continue
        e=ob.evaluated_get(dg)
        matrix=np.asarray(ref@e.matrix_world,dtype='f')
        box=np.asarray(e.bound_box)@matrix[:3,:3].T+matrix[:3,3]
        if box[:,2].min()>141. or box[:,2].max()<101.:continue
        b=Piece(ob,dg,ref)
        for x in changes.values():
            v=collide(x,b,record)
            if v:record['free'][x.name+' '+b.name]=v
    print(role,f,h,record['checks'],'self',record['self'],'body',record['contact'],'other',record['free'],flush=True)
    return record

if __name__=='__main__':
    roles,tag,heights,frames,*mode=sys.argv[sys.argv.index('--')+1:]
    stage()
    report={'source':hashlib.sha256((HERE/'__init__.py').read_bytes()).hexdigest(),'rows':[]}
    actors={r:actor(r) for r in roles}
    for i,f in enumerate(frames.split(',')):
        for role in roles:
            for h in map(float,heights.split(',')):
                row=sample(role,actors[role],int(f),h,'full' in mode or i==0)
                report['rows'].append(row)
        (HERE/(tag+'.json')).write_text(json.dumps(report,indent=1))
