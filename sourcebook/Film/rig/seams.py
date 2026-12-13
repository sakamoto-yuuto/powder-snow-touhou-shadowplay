"""Single-joint seam regression. Detect disconnections across authoring boundaries."""
import bpy,sys,numpy as np,json
from mathutils.bvhtree import BVHTree
from pathlib import Path
home=Path(__file__).resolve().parent
sys.path.insert(0,str(home))
sys.dont_write_bytecode=True
from test_poses import exercise
bpy.ops.wm.open_mainfile(filepath=str(home/'Rig.blend'),load_ui=False,use_scripts=False)
results={}
for r in 'YR':
    arm=bpy.data.objects[r+'.Rig']
    body=r+' | Portrait | Neck, clavicles and arms'
    hand=r+'.Hand.L.'+('Skin' if r=='Y' else 'Glove')
    face=next(o.name for o in arm.children if 'orbital cavities' in o.name)
    pairs=[
        ('wrist',body,hand),('neck',body,face),('ankle',r+' / L / Leg and instep',r+' / L / Court shoe'),
        ('shoulder',body,'Y • Lantern sleeve 1' if r=='Y' else 'R | Satin glove | Turned cuff L'),
        ('hem',r+' • Gathered white petticoat',r+' • Crinoline hem'),
    ]
    if r=='Y':pairs.extend([('wrist',hand,'Y.Hand.L.Cuff.Lower lace'),('wrist',body,'Y.Hand.L.Cuff.Satin'),('finger',hand,'Y.Hand.L.Nail.Index'),('shoulder','Y • Lantern sleeve 1','Y • Bicep band 1')])
    out=results[r]={}
    for probe in ['still','wrist','neck','ankle','shoulder','finger','hem']:
        exercise(arm,probe)
        bpy.context.view_layer.update()
        dg=bpy.context.evaluated_depsgraph_get()
        keys={s for label,a,b in pairs for s in (a,b) if probe in (label,'still')}
        trees={s:BVHTree.FromObject(bpy.data.objects[s],dg,deform=True) for s in keys}
        for label,a,b in pairs:
            if probe not in (label,'still'):continue
            ab=trees[a].overlap(trees[b])
            key=a+' + '+b
            if ab:gap=0.
            else:
                pts=bpy.data.objects[b].evaluated_get(dg).data.vertices
                gap=min(trees[a].find_nearest(v.co)[3] for v in pts)
            out.setdefault(key,{})[probe]=dict(overlap=len(ab),distance_cm=float(gap))
    for n,v in out.items():
        print(n,v,flush=True)
    exercise(arm,'still')
(home/'seams.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf8')
