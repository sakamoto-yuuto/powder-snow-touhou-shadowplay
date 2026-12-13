"""Verify that the optional layer leaves the existing streamed topology partition intact."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from inspect_fit import *
import relay

def membership(obs):
    return sorted(o.name for o in obs if o.type=='MESH' and relay.deform(o))

def sketch(objs):
    dg=refresh()
    return {o.name:(len(o.evaluated_get(dg).data.vertices),len(o.evaluated_get(dg).data.polygons)) for o in objs}

def snap(role,obs):
    dg=refresh()
    ref=refmap(role,dg)
    data={}
    for o in obs:
        if o.type!='MESH':continue
        if o.get('section') not in ('portrait','hair','gaze','solo','portamento','minuet','fingers'):continue
        p,t=geo(o,dg,ref)
        data[o.name]=p
    return data

def test(role,obs,height):
    changed=[o for o,_ in yoke._targets(role,obs)]
    skip={o.name for o in changed}
    assert changed
    state=membership(obs)
    topology=sketch(changed)
    before=snap(role,obs)
    yoke.attach(role,obs,height)
    after=snap(role,obs)
    assert state==membership(obs)
    assert sketch(changed)==topology
    assert set(before)==set(after)
    errors={name:float(np.max(np.abs(before[name]-after[name]))) for name in before if name not in skip}
    assert max(errors.values())<.00008,sorted(errors.items(),key=lambda pair:-pair[1])[:4]
    # The wrist region is part of the single skin mesh. Check actual evaluated wrist vertices.
    name=role+'.Port.Yoke'
    ob=bpy.data.objects[name]
    active=[m for m in ob.modifiers if m.type=='ARMATURE' and m.show_viewport]
    for m in active:m.show_viewport=False
    dg=refresh()
    z,_=geo(ob,dg,refmap(role,dg))
    for m in active:m.show_viewport=True
    idx=np.flatnonzero(z[:,2]<97.)
    err=float(np.max(np.abs(before[name][idx]-after[name][idx])))
    assert err<.00008
    yoke.restore(role,obs)
    restored=snap(role,obs)
    restored_max=max(float(np.max(np.abs(before[n]-restored[n]))) for n in before)
    assert restored_max<.00008
    assert state==membership(obs)
    result=dict(dynamic=len(state),parts=len(before),unchanged=len(errors),other_max_cm=max(errors.values()),
                wrist_vertices=len(idx),wrist_max_cm=err,restored_max_cm=restored_max,evaluated=topology)
    print(role,result,flush=True)
    return result

if __name__=='__main__':
    stage()
    sc=bpy.context.scene
    sc.frame_set(4277)
    obs={r:actor(r) for r in 'YR'}
    result={r:test(r,obs[r],3.12) for r in 'YR'}
    result['source']=hashlib.sha256((HERE/'__init__.py').read_bytes()).hexdigest()
    (HERE/'replay.json').write_text(json.dumps(result,indent=1))
