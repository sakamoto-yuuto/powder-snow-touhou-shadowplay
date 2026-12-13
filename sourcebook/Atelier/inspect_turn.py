import sys,os
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));os.chdir(ROOT)
import datetime as dt
def log(*v):
    s=dt.datetime.now().astimezone().isoformat(timespec='seconds')+' PID '+str(os.getpid())+' '+' '.join(map(str,v))
    with (ROOT/'HANDOFF.md').open('a',encoding='utf8')as f:print(s,file=f)
    print(s,flush=True)
import bpy,json
import numpy as np
from mathutils.bvhtree import BVHTree
from surface import Skull
from gaze import recess
def check(s):
    t=s.tris()
    tris=t.tolist()
    e=sorted({(min(a,b),max(a,b)) for poly in s.faces for a,b in zip(poly,poly[1:]+poly[:1])})
    assert len(s.verts)-len(e)+len(s.faces)==2
    rows=[]
    poses=s.states()
    labels=['Rest','Ah','Oo','Smile']
    from variation import corrected
    tested=[]
    names=[]
    for sg in (-1,1):
        profile=np.stack([corrected(s.role,q,sg)for q in poses])
        for a in (.32,.82,1.0):
            moved=poses*(1.-a)+profile*a
            for result,name in zip(moved,labels):
                tested.append(result);names.append(str(a*sg)+name)
            for i,j in [(0,1),(0,2),(1,3),(2,3),(1,2)]:
                tested.append((moved[i]+moved[j])/2.);names.append(str(a*sg)+labels[i]+'-'+labels[j])
    labels=names
    poses=tested
    z=np.asarray(e).T
    for label,v in zip(labels,poses):
        v=np.asarray(v,'f4')
        bv=BVHTree.FromPolygons(v.tolist(),tris,all_triangles=True,epsilon=0.)
        bad=[(a,b)for a,b in bv.overlap(bv) if a<b and not set(tris[a]).intersection(tris[b])]
        a,b,c=v[t.T]
        n=np.cross(b-a,c-a)
        area=np.linalg.norm(n,axis=1)/2.
        vol=(a*n).astype('f8').sum()/6.
        assert vol>0 and np.min(area)>0.
        left,right=v[z]
        q=np.linalg.norm(right-left,axis=1)
        region=(abs(left[:,0])>.9)&(abs(left[:,0])<6.58)&(left[:,1]<-2.3)&(left[:,2]>146.1)&(left[:,2]<150.72)
        region=region & ((((abs(left[:,0])-3.73)/2.82)**2+((left[:,2]-148.43)/2.21)**2)<1.)
        stat=dict(label=label,vol=round(float(vol),6),self=len(bad),
                  min_area=float(area.min()),shortest_edge=float(q.min()),max_edge=float(q.max()),
                  socket_p95=float(np.quantile(q[region],.95)),socket_xz_max=float(np.max(np.linalg.norm((left-right)[region][:,[0,2]],axis=1))))
        rows.append(stat)
        if bad:
            print(label,len(bad),np.round(a[[p[0]for p in bad[:2]]],3),flush=True)
    report=dict(points=len(s.verts),quads=sum(len(f)==4 for f in s.faces),edges=len(e),faces=len(s.faces),morphs=rows)
    log('Head topology',s.role,len(s.verts),len(rows),'looks, defects',sum(r['self'] for r in rows),'socket XZ max',rows[0]['socket_xz_max'])
    return report
if __name__=='__main__':
    tag=sys.argv[-1] if '--' in sys.argv else 'skin'
    log('Blender topology audit',tag,bpy.app.version_string)
    out=ROOT/'evidence'/(tag+'.json')
    rep={}
    for role in 'YR':
        m=Skull(role,recess).model()
        rep[role]=check(m)
        out.write_text(json.dumps(rep,indent=2),'utf8')
    log('Evidence',out)
    if sum(u['self'] for v in rep.values() for u in v['morphs']):raise ValueError('nonadjacent triangles')
