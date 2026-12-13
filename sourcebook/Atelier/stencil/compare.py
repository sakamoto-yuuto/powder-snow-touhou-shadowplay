"""Numerical sensitivity on the valence-56 poles. Does not write any tables."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scene import *
from build import calculate
from read import load
sc,allmods=scene()
dg=mode(allmods,False)
mods={o:m for o,m in allmods.items() if o.name in ('Y.M.Puff.L','Y.M.Puff.R')}
versions={}
for ob,sub in mods.items():
    me=bpy.data.meshes.new_from_object(ob.evaluated_get(dg),depsgraph=dg,preserve_all_data_layers=True)
    copy=bpy.data.objects.new('numerics',me)
    sc.collection.objects.link(copy)
    copy.modifiers.new('Probe','SUBSURF')
    (p,i,w),_=calculate(copy,sub,3,normalize=False)
    P,I,_=load(ob.name)
    assert np.array_equal(P,p) and np.array_equal(i,I)
    c=np.ones_like(points(me))
    c[:,1]=.82;c[:,2]=1.17
    me.vertices.foreach_set('co',c.ravel())
    me.update()
    graph()
    identity=points(copy.evaluated_get(dg).data)/c[0,:]
    rows=np.repeat(np.arange(len(p)-1,dtype='i4'),np.diff(p))
    affine=np.add.reduceat(w.astype('f8'),p[:-1])
    W=(w/affine[rows]).astype('f4')
    log('row',ob.name,affine[1680:1682],identity[1680:1682])
    versions[ob]=i,rows,dict(normalized=W,raw=w,constant=W*identity.mean(axis=1)[rows],
                             projected=W*identity[:,0][rows])
    bpy.data.objects.remove(copy,do_unlink=True)
    bpy.data.meshes.remove(me)
    graph()
frames=[1,93,458,712,1284,1560,2111,2391,2775,3024,3260,3520,3890,4000,4566,5011,5240,5901,6120]
cages={}
for f in frames:
    sc.frame_set(f)
    cages[f]={o:points(o.evaluated_get(dg).data) for o in mods}
dg=mode(mods,True)
result=[]
for f in frames:
    sc.frame_set(f)
    for ob in mods:
        native=points(ob.evaluated_get(dg).data)
        i,r,tables=versions[ob]
        v=cages[f][ob][i]
        for mode_name,w in tables.items():
            out=np.zeros_like(native)
            for k in range(3):np.add.at(out[:,k],r,v[:,k]*w)
            dx=out.astype('f8')-native
            d=np.linalg.norm(dx,axis=1)
            result.append(dict(frame=f,name=ob.name,mode=mode_name,max=float(d.max()),rms=float(np.sqrt((d*d).mean())),
                               top=int(d.argmax()),pole=dx[1680:1682].tolist()))
for kind in tables:
    rows=[r for r in result if r['mode']==kind]
    log(kind,max(r['max'] for r in rows),max(r['rms'] for r in rows),np.mean([r['pole'] for r in rows],axis=(0,1)))
(HERE/'sensitivity.json').write_text(json.dumps(result,indent=1),'utf8')
