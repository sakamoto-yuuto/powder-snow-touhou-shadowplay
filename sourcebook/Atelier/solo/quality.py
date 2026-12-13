"""Evaluated meshes, real lip materials, deterministic time samples and physical clearance."""
from pathlib import Path
import sys,time
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from stage import *


class Mesh:
    def __init__(self,ob,dg):
        self.key=ob.name
        self.v,self.f=data(ob,dg)
        self.bound=self.v.min(0),self.v.max(0)
        self._tree=None
    @property
    def tree(self):
        if self._tree is None:
            self._tree=BVHTree.FromPolygons(self.v.tolist(),self.f.tolist(),all_triangles=True)
        return self._tree
    def hits(self,other):
        if separated(self.bound,other.bound):return []
        return self.tree.overlap(other.tree)
    def selfpairs(self):
        return sum(1 for i,j in self.tree.overlap(self.tree) if i<j and not set(self.f[i]).intersection(self.f[j]))


def separated(a,b):
    return np.any(a[0]>b[1]) or np.any(a[1]<b[0])


def local(v,base):
    m=np.array(base.inverted())
    return v@m[:3,:3].T+m[:3,3]


def cylinder_gap(v,f,r=1.32):
    p=v[:,:2]
    ds=np.sum(p*p,axis=1)
    best=ds.min()
    for k in range(3):
        a=p[f[:,k]]
        d=p[f[:,(k+1)%3]]-a
        s=np.clip(-(a*d).sum(1)/(np.maximum((d*d).sum(1),1.e-16)),0.,1.)
        best=min(best,np.min(np.sum((a+d*s[:,None])**2,axis=1)))
    return float(np.sqrt(best)-r)*10


def projection(v,yaw,pitch):
    a,p=radians(SIDE*yaw),radians(pitch)
    x=np.array([cos(a),sin(a),0.])
    z=np.array([sin(a)*cos(p),-cos(a)*cos(p),sin(p)])
    u=v-[SIDE*2.,-8.,134.]
    return u@np.cross(z,x)*164./(164.-u@z)


def lip(dg,obj):
    ev=obj.evaluated_get(dg)
    me=ev.data
    v,f=data(obj,dg)
    ix=np.empty(len(f),'i4')
    me.loop_triangles.foreach_get('material_index',ix)
    return v[np.unique(f[(ix>0)&(ix<=5)])]


def state(arm,root):
    return np.vstack([np.array(root.matrix_world)]+[np.array(b.matrix) for b in arm.pose.bones])


def check():
    start=time.perf_counter()
    arm,obs,mic=create(True)
    root=mic[0]
    allmesh=[o for o in obs if o.type in ('MESH','CURVE') and not o.hide_render]
    byname={o.name:o for o in allmesh}
    yoke=next(o.name for o in allmesh if '.Yoke' in o.name)
    grip=[o for o in allmesh if o.name==HAND or ('.Nail.' in o.name and o.name.endswith(SUFFIX))]
    cuffs=[o for o in allmesh if o.name.startswith('Y.Cuff.') and o.name.endswith(SUFFIX)]
    assert (len(grip),len(cuffs))==((6,3) if ROLE=='Y' else (1,0))
    say('check',yoke,len(grip),len(cuffs),'against',len(allmesh),'meshes')
    times=[0.,.04,.08,.11,.14,.17,.20,.23,.26,.285,.31,.33,.35,.365,.38,.40,.425,.45,.475,.50,
           .525,.55,.575,.6,.62,.635,.65,.67,.69,.715,.74,.77,.80,.83,.86,.89,.92,.96,1.]
    if 'smoke' in args:times=[0.,.2,.4,.5,.6,.75,1.]
    states={};rows=[];problems=[]
    for t in times:
        m=metric(arm,mic,t)
        states[t]=state(arm,root)
        dg=bpy.context.evaluated_depsgraph_get()
        group=[Mesh(o,dg) for o in grip]
        band=[Mesh(o,dg) for o in cuffs]
        prop=[Mesh(o,dg) for o in mic[1:]]
        hand=next(o for o in group if o.key==HAND)
        palm=local(hand.v,root.matrix_world)
        if t==0:ref=palm.copy()
        m['drift_mm']=float(np.linalg.norm(palm-ref,axis=1).max())*10
        m['gap_mm']=cylinder_gap(palm,hand.f)
        m['palm_self']=hand.selfpairs()
        errors=[]
        def compare(a,b):
            pairs=a.hits(b)
            if not pairs:return
            if a==hand and b.key==yoke:
                ix=np.array(pairs)[:,0]
                dist=np.linalg.norm(a.v[a.f[ix]]-m['wrist'],axis=-1)
                m['weld_radius_cm']=float(dist.max())
                if dist.max()<2.65:return
            errors.append((a.key,b.key,len(pairs)))
        for a in group+band:
            for b in prop:compare(a,b)
        for a in band:
            for b in group:compare(a,b)
        tested=0
        colliders=group+prop+band
        for ob in allmesh:
            if ob in grip or ob in cuffs:continue
            dep=ob.evaluated_get(dg)
            box=np.array([dep.matrix_world@Vector(p) for p in dep.bound_box])
            bounds=box.min(0),box.max(0)
            if all(separated(x.bound,bounds) for x in colliders):continue
            other=Mesh(ob,dg)
            tested+=1
            for a in colliders:compare(a,other)
        m['against_meshes']=tested
        mouth=lip(dg,byname[ROLE+'.Face.Oval'])
        near=np.vstack([x.v for x in colliders])
        m['projected_gap_mm']={str(SIDE*yaw)+'/'+str(pitch):float(projection(mouth,yaw,pitch).min()-projection(near,yaw,pitch).max())*10
                              for yaw,pitch in [(0,0),(26,0),(36,4),(56,0),(89,0)]}
        m['mouth_to_head_mm']=float(np.linalg.norm(mouth-m['head'],axis=1).min()-2.45)*10
        m['overlaps']=errors
        if errors or m['palm_self'] or m['gap_mm']<0 or m['drift_mm']>.002 or min(m['projected_gap_mm'].values())<=0:
            say('issue',t,errors,m['palm_self'],m['gap_mm'],m['drift_mm'],m['projected_gap_mm'])
            problems.append(t)
        rows.append(m)
        if len(rows)%5==0:say('tested',len(rows),round(time.perf_counter()-start,2),'s',len(problems),'issues')
    delta=0.
    for t in (.5,0.,.4,1.,.2,.6):
        solo.perform(arm,t)
        delta=max(delta,float(np.abs(state(arm,root)-states[t]).max()))
    result=dict(role=ROLE,samples=len(rows),issues=problems,repeat_delta=delta,
        start_end_delta=float(np.abs(states[0]-states[1]).max()),
        wrist_error_mm=max(r['error'] for r in rows)*10,grip_drift_mm=max(r['drift_mm'] for r in rows),
        barrel_gap_mm=min(r['gap_mm'] for r in rows),lip_to_mic_mm=min(r['mouth_to_head_mm'] for r in rows),
        projection_lip_to_hand_mic_mm={k:min(r['projected_gap_mm'][k] for r in rows) for k in rows[0]['projected_gap_mm']},
        seconds=round(time.perf_counter()-start,2))
    (here/(tag+'.json')).write_text(json.dumps(dict(result=result,rows=rows),indent=2),encoding='utf8')
    say('summary',result)
    assert not problems and max(result['start_end_delta'],delta)<1.e-6 and result['wrist_error_mm']<.001


if __name__=='__main__':check()
