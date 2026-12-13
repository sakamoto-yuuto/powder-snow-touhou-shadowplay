from pathlib import Path
import sys,time,json
ROOT=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT))
sys.dont_write_bytecode=True
import bpy,numpy as np,relay,salon
log=salon.log
sc=bpy.context.scene
s=bpy.context.preferences.system
log('System',[(q,getattr(s,q)) for q in dir(s)if 'subdiv'in q])
if hasattr(s,'use_gpu_subdivision'):s.use_gpu_subdivision=False
work=[ob for ob in sc.objects if relay.deform(ob)]
for ob in sc.objects:
    for m in ob.modifiers:
        if m.name.startswith('Plume'):m.show_viewport=False
allrows={}
for stage in ('eager','bare','revive'):
    if stage!='eager':
        for ob in work:
            for m in ob.modifiers:
                if m.type=='SUBSURF':m.show_viewport=stage=='revive'
    details=[]
    tick=time.perf_counter
    for i in range(3421,3428):
        x=tick();sc.frame_set(i);dg=bpy.context.evaluated_depsgraph_get();t=tick();items=[]
        for ob in work:
            a=tick();proxy=ob.evaluated_get(dg);b=tick();me=proxy.data;c=tick();v=len(me.vertices);d=tick()
            xyz=np.empty((v,3),'f');nr=np.empty_like(xyz)
            me.attributes['position'].data.foreach_get('vector',xyz.ravel());e=tick()
            me.vertex_normals.foreach_get('vector',nr.ravel());f=tick()
            items.append([ob.name,v,*[round(1000*(q-p),3)for p,q in zip([a,b,c,d,e],[b,c,d,e,f])]])
        details.append(dict(frame=i,eval=round((t-x)*1000,3),total=round((tick()-x)*1000,3),items=items))
    times=np.array([(q['eval'],q['total'])for q in details])
    log(stage,'medians',np.median(times,0).round(2).tolist(),'points',sum(u[1]for u in items),'splits',np.sum([u[2:]for u in items],axis=0).round(2).tolist())
    allrows[stage]=details
(ROOT/'evidence/meshprofile.json').write_text(json.dumps(allrows),'utf8')
