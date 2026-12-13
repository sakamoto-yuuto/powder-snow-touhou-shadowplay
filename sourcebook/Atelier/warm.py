from pathlib import Path
import sys,time,json
ROOT=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT))
sys.dont_write_bytecode=True
import bpy,numpy as np,relay,salon
log=salon.log
sc=bpy.context.scene;tick=time.perf_counter
s=bpy.context.preferences.system
s.use_gpu_subdivision=False
work=[ob for ob in sc.objects if relay.deform(ob)]
for ob in sc.objects:
    for m in ob.modifiers:
        if m.name.startswith('Plume'):m.show_viewport=False
mods={};topo=[]
for ob in work:
    subs=[m for m in ob.modifiers if m.type=='SUBSURF' and m.show_viewport]
    if not subs:continue
    es=salon.read(ob.data.edges,'vertices','i',2)
    degree=np.bincount(es.ravel())
    loops=salon.read(ob.data.polygons,'loop_total','i',1)
    topo.append([ob.name,len(ob.data.vertices),int(degree.max()),int(loops.max()),[(m.levels,m.use_limit_surface,m.subdivision_type,m.quality)for m in subs]])
    mods[ob]=ob.modifiers.new('Timing only','SMOOTH')
    mods[ob].factor=1e-8
(ROOT/'evidence/component-graph.json').write_text(json.dumps(topo,indent=1),'utf8')
log('Subdivided',len(topo),'max',max(q[2]for q in topo),'corners',max(q[3]for q in topo))
for threads in ['neutral','activated','normals','flat']:
    if threads=='flat':
        for ob,m in list(mods.items()):ob.modifiers.remove(m)
    details=[]
    for i in range(3890,3896):
        x=tick();sc.frame_set(i);dg=bpy.context.evaluated_depsgraph_get();t=tick()
        meshes=[ob.evaluated_get(dg).data for ob in work]
        u=tick()
        for me in meshes:
            xyz=np.empty((len(me.vertices),3),'f')
            me.attributes['position'].data.foreach_get('vector',xyz.ravel())
            if threads=='normals':me.vertex_normals.foreach_get('vector',xyz.ravel())
        h=tick()
        details.append([(t-x)*1000,(u-t)*1000,(h-u)*1000,(h-x)*1000])
    log(threads,np.median(details,axis=0).round(2).tolist())
