import os,sys,bpy
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from probe import *
import portamento,minuet
log(('PID',os.getpid(),'seams',ver))
record={}
for role in 'YR':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    upper=portamento.build(role)[0]
    prev=set(bpy.context.scene.objects)
    minuet.build(role)
    gowns=[o for o in bpy.context.scene.objects if o not in prev and o.type=='MESH']
    for rig in build(role):
        side=rig['hand_side']
        tag=ver+role+suffix(side)[1:]
        bpy.context.view_layer.update()
        dg=bpy.context.evaluated_depsgraph_get()
        hand=next(o for o in rig.children if o.get('part')=='hand')
        v,n,t=scan(hand,dg)
        tree=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
        best,which,contact=1e9,None,0
        v2,n2,t2=scan(upper,dg)
        arm=BVHTree.FromPolygons(v2.tolist(),t2.tolist(),all_triangles=True)
        neighbors=tree.overlap(arm)
        z=v[t[[a for a,b in neighbors]],2]
        assert neighbors and z.min()>83 and z.max()<86
        for ob in gowns:
            g,_,f=scan(ob,dg)
            if len(g)<3 or g[:,2].min()>89 or (g[:,0]*side).max()<16:continue
            sample=g[f].mean(1)
            f=f[(sample[:,2]<91)&(sample[:,0]*side>14)&(np.abs(sample[:,1])<17)]
            if not len(f):continue
            fg=BVHTree.FromPolygons(g.tolist(),f.tolist(),all_triangles=True)
            contact+=len(tree.overlap(fg))
            ds=min((tree.find_nearest(g[j])[3] for j in np.unique(f)),default=1e9)
            ds=min(ds,min(fg.find_nearest(x)[3] for x in v))
            if ds<best:best,which=ds,ob.name
        log((tag,'wrist z',z.min(),z.max(),'hand/gown samples',best,which,'pairs',contact))
        record[tag]=dict(wrist_z=[float(z.min()),float(z.max())],sample_gap_cm=float(best),
                         nearest=which,intersections=contact)
        if side==1:check(rig,tag,[upper])
(base/(ver+'-assembly.json')).write_text(json.dumps(record,indent=2),encoding='utf-8')
assert all(q['intersections']==0 and q['sample_gap_cm']<20 for q in record.values())
log('PASS')
