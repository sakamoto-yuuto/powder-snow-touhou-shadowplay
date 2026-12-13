"""Measure edge stretch under one-joint probes without animating the file."""
from pathlib import Path
from scipy.spatial.transform import Rotation
import numpy as np
import ast
home=Path(__file__).resolve().parent
spec=ast.parse((home/'test_poses.py').read_text(encoding='utf-8-sig'))
probes=ast.literal_eval(next(x for x in spec.body if isinstance(x,ast.Assign)).value)
for r in 'YR':
    with np.load(home/f'{r}.npz') as f:d=dict(f)
    for label,(name,axis,angle) in probes.items():
        joint=list(d['bone_names']).index(name)
        active=np.zeros(len(d['bone_names']),bool)
        active[joint]=True
        for k,i in enumerate(d['parents']):
            if i!=-1 and active[i]:active[k]=True
        m=d['rest'][joint].astype('f8')
        a=m[:3,:3]@np.array(axis)
        rot=Rotation.from_rotvec(a*np.deg2rad(angle)).as_matrix()
        for k,n in enumerate(d['mesh_names']):
            if 'Neck,' not in n and n not in ('Y.Hand.L.Skin','R.Hand.L.Glove') and ('/ L / Leg' not in n) and not any(x in n for x in ['Lantern sleeve 1','Satin glove | Turned cuff L','R · Ponytail | arch','Y · Mantle | long fall','Gathered overskirt','box pleats','Hand.L.Cuff.Satin']):continue
            v,w=d['vert_offsets'][k:k+2]
            e,g=d['tri_offsets'][k:k+2]
            frac=(active[d['ids'][v:w]]*d['weights'][v:w]).sum(axis=1)
            if frac.max()-frac.min()<.00001:continue
            p=d['verts'][v:w].astype('f8')
            q=p+((p-m[:3,3])@(rot.T-np.eye(3)))*frac[:,None]
            t=d['tris'][e:g].astype('i')-v
            l,h=t.ravel(),np.roll(t,1,axis=1).ravel()
            affected=abs(frac[l]-frac[h])>.00001
            l,h=l[affected],h[affected]
            base=np.linalg.norm(p[l]-p[h],axis=1)
            ratio=np.linalg.norm(q[l]-q[h],axis=1)/np.maximum(base,1.e-7)
            if not len(ratio):continue
            print(r,label,n,len(ratio),'p1/50/99/99.9/100',np.round(np.percentile(ratio,[1,50,99,99.9,100]),2),'peak_at',p[l[ratio.argmax()]].round(2),'max_delta',round(float((base*(ratio-1)).max()),3))
