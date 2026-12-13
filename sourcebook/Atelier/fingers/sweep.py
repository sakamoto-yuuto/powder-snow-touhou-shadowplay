"""Read back saved armatures, recompute all tested gaps and triangle crossings."""
import sys,os,time
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from mic import *
from probe import BVHTree,args

def tree(v,t):
    return BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)

def clearance_mesh(v,t,c):
    # Ideal cylinder is slightly larger than the eighty-sided true barrel.
    p=v[:,[0,2]]-c
    d0=np.sum(p*p,1)
    a=t[d0[t].min(1)<(np.sqrt(d0.min())+.6)**2]
    m=d0.min()
    for i in range(3):
        x=p[a[:,i]]; y=p[a[:,(i+1)%3]]
        e=y-x
        u=np.clip(-(x*e).sum(1)/np.maximum((e*e).sum(1),1.e-16),0,1)
        m=min(m,np.sum((x+e*u[:,None])**2,axis=1).min())
    return float(np.sqrt(m)-rad)*10


def test():
    start=time.perf_counter()
    log(('sweep PID',os.getpid(),args))
    bpy.ops.wm.open_mainfile(filepath=str(base/(ver+'.blend')),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    rig=sc.objects['Y.Fingers.L']
    hand=sc.objects['Y.Hand.L']
    mic=sc.objects['Vocal / grip origin']
    sets,dig=mask(hand)
    stride=int(args[1]) if len(args)>1 else 1
    records=[]; hit=[]
    ref=None
    max_drift=0.
    for k in sorted(set(list(range(0,433,stride))+[0,42,94,156,216,276,338,390,432])):
        sc.frame_set(k//2,subframe=(k%2)*.5)
        dg=bpy.context.evaluated_depsgraph_get()
        v,n,t=scan(hand,dg)
        tv=tree(v,t)
        pairs=[(a,b) for a,b in tv.overlap(tv) if a<b and not(set(t[a])&set(t[b]))]
        x=range_points(hand)
        c=project(np.array(mic.location))[[0,2]]
        gap=clearance_mesh(x,t,c)
        d=clearance(x,c)
        barrel=[];nails=[]
        for ob in list(rig.children)+list(mic.children):
            if ob==hand:continue
            q,_,f=scan(ob,dg)
            if ob.get('part')=='nail':nails.append((ob.name,tree(q,f)))
            elif ob.parent==mic:barrel.append((ob.name,tree(q,f)))
        collisions=[]
        for name,b in barrel:
            for key,h in [('palm',tv)]+nails:
                pairs2=h.overlap(b)
                if pairs2:collisions.append([key,name,len(pairs2)])
        for n,(name,h) in enumerate(nails):
            number=(D+('thumb',)).index(name.split('.')[2])+1
            # Nail bed is intentionally embedded in its own distal pad.
            other=sum(1 for _,b in h.overlap(tv) if number not in dig[t[b]])
            if other:collisions.append([name,'other digits',other])
            for other_name,other_h in nails[n+1:]:
                if h.overlap(other_h):collisions.append([name,other_name])
        if 156<=k<=276:
            if ref is None:ref=x.copy()
            max_drift=max(max_drift,float(np.max(np.linalg.norm(x-ref,axis=1)))*10)
        record=dict(t=k/2,gap_mm=round(gap,5),samples_mm=[round(float(d[dig==j].min()*10),5) for j in range(6)],
                    selfpairs=len(pairs),intersections=collisions)
        records.append(record)
        if pairs or collisions or gap<0:
            hit.append(record)
            if len(hit)<7:
                log(('issue',record))
        if k in (0,42,94,120,156,216) and stride!=1:
            check(rig,ver+'-'+str(k//2),list(mic.children))
        if k%80==0:log(('at',k/2,'gaps',record['gap_mm'],'self',len(pairs),'total issues',len(hit)))
    summary=dict(samples=len(records),stride_frames=stride/2,min_gap_mm=min(a['gap_mm'] for a in records),
        max_drift_mm=max_drift,problems=len(hit),hold=next(x for x in records if x['t']==78),
        seconds=time.perf_counter()-start)
    log(summary)
    (base/(ver+'-sweep'+str(stride)+'.json')).write_text(json.dumps(dict(summary=summary,records=records)),encoding='utf8')
    assert not hit and max_drift<.001
    assert all(0<x<1 for x in summary['hold']['samples_mm'][1:])
    log('PASS')

if __name__=='__main__':test()
