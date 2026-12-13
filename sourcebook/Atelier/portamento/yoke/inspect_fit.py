"""Read-only dynamic checks on the saved production take and on unbound salon builds."""
from pathlib import Path
import sys,os,time,json,argparse,hashlib
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(HERE))
import bpy, numpy as np
from mathutils.bvhtree import BVHTree
import salon
salon.log=lambda *a:print(*a,flush=True)
os.chdir(HERE)
from portamento import yoke
from types import SimpleNamespace

def stage():
    file=ROOT/'library'/'StageE.blend'
    bpy.ops.wm.open_mainfile(filepath=str(file),load_ui=False,use_scripts=False)
    for ob in bpy.context.scene.objects:
        for m in ob.modifiers:
            if m.name.startswith('Plume'):m.show_viewport=False
    bpy.context.view_layer.update()

def actor(role):
    return [o for o in bpy.context.scene.objects if o.name.startswith(role+'.') and o.get('section')]

def setup(role,basis):
    import orchestra
    opt=SimpleNamespace(parts='portrait,gaze,hair,portamento,minuet,fingers',vocal=True,bind=True,sway=True,gesture=None)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    old=orchestra.attach
    def add(r,assembly):
        yoke.restore(r,assembly)  # tolerate an already integrated main-line call in this test process
        targets=list(yoke._targets(r,assembly))
        orig=[(o,yoke._coords(o.data.vertices)) for o,_ in targets]
        print('Targets',[(o.name,len(x),float(x[:,2].max())) for o,x in orig],flush=True)
        for direct in (False,True):
            for size in [2.,2.28,2.65,3.3,4.,2.28]:
                yoke.attach(r,assembly,size,basis=direct)
                for ob,a in orig:
                    b=yoke._coords(ob.data.vertices)
                    assert np.array_equal(a[:,:2],b[:,:2])
                    if ob.data.shape_keys:
                        assert np.array_equal(a,b)
                        key=ob.data.shape_keys.key_blocks[yoke.KEY]
                        b=yoke._coords(key.data)
                        b=a+(b-a)*key.value
                    error=np.abs(a[:,2]+size*yoke._field(r,a,ob.name)-b[:,2])
                    assert error.max()<.00005,(ob.name,error.max())
            yoke.restore(r,assembly)
            for ob,a in orig:
                assert ob.data.shape_keys is None and yoke.SOURCE not in ob.data
                assert np.array_equal(a,yoke._coords(ob.data.vertices))
        print('Both modes reversible and idempotent. Attaching before FK.',flush=True)
        yoke.attach(r,assembly,2.65,basis=basis)
        rig=old(r,assembly)
        for o,rigid in targets:
            if rigid:
                assert o.data.shape_keys is None and o.parent_type=='BONE'
            else:
                assert any(k.type=='ARMATURE' for k in o.modifiers)
        return rig
    try:
        orchestra.attach=add
        return salon.build(role,opt)[0]
    finally:
        orchestra.attach=old

def refresh():
    bpy.context.view_layer.update()
    return bpy.context.evaluated_depsgraph_get()

def refmap(role,dg):
    return bpy.data.objects[role+'.Orchestra'].evaluated_get(dg).matrix_world.inverted()

def geo(o,dg,ref):
    ob=o.evaluated_get(dg)
    me=ob.data
    m=np.asarray(ref@ob.matrix_world,dtype='f')
    x=yoke._coords(me.vertices)
    p=x@m[:3,:3].T+m[:3,3]
    t=salon.read(me.loop_triangles,'vertices','i',3)
    return p,t

def testbands(role,objects):
    ob=next(o for o in objects if o.name==role+'.Port.Yoke')
    me=ob.data
    v=yoke._coords(me.vertices)
    delta=yoke._field(role,v)
    if role=='R':
        idx=np.unique([i for f in me.polygons if f.material_index!=0 for i in f.vertices])
        print('Glove',len(idx),v[idx].min(0),v[idx].max(0),'shift',max(delta[idx]),flush=True)
        assert max(delta[idx])<1.e-8
    assert not delta[v[:,2]<105.6].any()
    assert not delta[v[:,2]>138.48].any()
    print('Runtime:',[(o.name,o.get('section')) for o in objects if o.get('section')=='hair' and o.type=='MESH'],flush=True)

if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    if 'stage' in args:stage()
    for role in args[0]:
        obs=actor(role) if 'stage' in args else setup(role,'basis' in args)
        testbands(role,obs)
        dg=refresh()
        for ob,_ in yoke._targets(role,obs):
            p,t=geo(ob,dg,refmap(role,dg))
            print(ob.name,len(p),len(t),p.min(0).round(2),p.max(0).round(2))
