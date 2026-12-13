"""Record the true horizontal silhouette limits after Catmull-Clark and any shape keys."""
import sys, json
from pathlib import Path
sys.dont_write_bytecode=True
import bpy
from mathutils.bvhtree import BVHTree
import numpy as np

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from portamento import build
tag=sys.argv[sys.argv.index('--')+1]


def cuts(obj,dg):
    me=obj.evaluated_get(dg).data
    v=np.array([v.co[:] for v in me.vertices])
    e=np.array([e.vertices[:] for e in me.edges])
    return v[e],BVHTree.FromPolygons(v,[list(f.vertices) for f in me.polygons])


def section(edges,z):
    a,b=edges[:,0],edges[:,1]
    which=(a[:,2]<z)!=(b[:,2]<z)
    r,s=a[which],b[which]
    sample=r+(s-r)*((z-r[:,2])/(s[:,2]-r[:,2]))[:,None]
    return [round(val,4) for val in [sample[:,0].min(),sample[:,0].max(),
                                       sample[:,1].min(),sample[:,1].max()]]


def posture(parts):
    dg=bpy.context.evaluated_depsgraph_get()
    foot=[ob for ob in parts if ob.name.endswith('.L') and
          any(key in ob.name for key in ['Hosiery','Pump','Heel'])]
    data={ob.name.split('.')[2]:cuts(ob,dg) for ob in foot}
    edges=np.concatenate([val[0] for val in data.values()])
    heights=[1,2,4,6,8,10,12,14,16,20,24,28,32,36,40,44,48,52,56,60]
    limits={z:section(edges,z) for z in heights}
    info={'half_gap_cm':round(float(edges[:,:,0].min()),5),
          'contacts':{key:round(float(data[key][0][:,:,2].min()),5) for key in ['Pump','Heel']},
          'interface_pairs':{a+'.'+b:len(data[a][1].overlap(data[b][1])) for a,b in
                             [('Pump','Heel'),('Pump','Hosiery'),('Heel','Hosiery')]}}
    print(info)
    return {'limits':limits,**info}


all_data={}
for role in 'YR':
    parts=build(role)
    bpy.context.view_layer.update()
    poses={ 'display':posture(parts) }
    if any(ob.data.shape_keys for ob in parts):
        for ob in parts:
            if ob.data.shape_keys:
                ob.data.shape_keys.key_blocks[1].value=0.
        bpy.context.view_layer.update()
        poses['basis']=posture(parts)
    else:
        poses['basis']=poses['display']
    all_data[role]=poses
(here/f'{tag}-fit.json').write_text(json.dumps(all_data,indent=1))
