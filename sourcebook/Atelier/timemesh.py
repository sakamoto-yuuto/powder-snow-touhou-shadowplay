import sys,os,time,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT))
sys.dont_write_bytecode=True
import numpy as np,bpy,salon,relay
from salon import log
sc=bpy.context.scene
for o in sc.objects:
    for m in o.modifiers:
        if m.name.startswith('Plume'):m.show_viewport=False
work=[ob for ob in sc.objects if relay.deform(ob)]
log('Compare mesh data paths',len(work))
timer=time.perf_counter
tables=[]
for name,k,attr,n,nattr in [('raw','vertices','co','vertices','normal'),('typed','pos','vector','vertex_normals','vector'),('pos','pos','vector','',''),('geo','vertices','co','','')]:
    d=[]
    for i in [105,216,288,349,548]:
        a=timer();sc.frame_set(i);dg=bpy.context.evaluated_depsgraph_get();b=timer()
        objs=[ob.evaluated_get(dg).data for ob in work]
        count=sum(len(ob.vertices) for ob in objs)
        p=np.empty((count,3),'f');v=np.empty_like(p)
        offset=0;a1=timer()
        for ob in objs:
            z=ob.attributes['position'].data if k=='pos'else getattr(ob,k)
            z.foreach_get(attr,p[offset:offset+len(z)].ravel());offset+=len(z)
        c=timer()
        if n:
            offset=0
            for ob in objs:
                z=getattr(ob,n);z.foreach_get(nattr,v[offset:offset+len(z)].ravel());offset+=len(z)
        e=timer()
        d.append(np.array([b-a,a1-b,c-a1,e-c,count/1000./1000.])*1000)
    t=np.median(np.array(d),axis=0)
    tables.append(dict(method=name,frame_ms=t[0],objects_ms=t[1],positions_ms=t[2],normals_ms=t[3],thousand_vertices=t[4]))
    log(name,t.round(2).tolist())
(ROOT/'evidence/iter_timing.json').write_text(json.dumps(tables,indent=1),'utf8')
