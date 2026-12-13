"""Headless Yuki performance and reproducible secondary-motion checks."""
import sys,os
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import bpy,numpy as np,json
from legato.probe import build,Set,coords
args=sys.argv[sys.argv.index('--')+1:]
tag=args[0]
out=HERE/(tag+'.json')
print('PID',os.getpid(),args,flush=True)
obs,rig,mics=build('full' in args)
o=Set(obs,mics)
report=dict(states=[],blockers=[],tag=tag)
if 'baseline' in args:
    for t in [0,.5]:
        o.pose(rig,t)
        for side,back in [(0.,0.),(1.,0.),(-1.,0.),(1.,.5),(-1.,1.)]:
            # Counterexample. Only sweep in X/Y, with no upward return.
            positions={}
            for name,v in o.original.items():
                u=np.clip((142.-v[:,2])/39.44,0.,1.)**2
                positions[name]=v+u[:,None]*np.asarray([2.83*side,2.23*back,0.],dtype='f4')
            r=o.inspect(positions)
            r.update(pose=t,side=side,back=back)
            print('SWEEP',t,side,back,r['hits'],r['min_bow'],flush=True)
            report['states'].append(r)
        report['blockers']=[n for n,b,tree in o.obstacles]
    out.write_text(json.dumps(report,indent=1),encoding='utf8')
    assert any(state['hits'] for state in report['states'] if state['side']!=0.)
    assert not any(state['hits'] for state in report['states'] if state['side']==0.)

else:
    import legato,solo
    before=set(bpy.data.objects)
    ctrl=legato.attach('Y',obs,rig)
    assert ctrl==legato.attach('Y',obs,rig)
    assert set(bpy.data.objects)-before=={ctrl}
    assert legato.attach('R',obs,rig) is None
    assert not any(q.data.shape_keys for q in obs if q.type=='MESH' and q.get('hair_zone') not in (None,'Back'))
    report['count']=len(o.hair)
    report['name']=ctrl.name
    assert legato.settle(ctrl,3.,-2.)==ctrl and ctrl['side']==1 and ctrl['back']==0
    legato.settle(ctrl,0.,0.)
    bpy.context.view_layer.update()
    def state():
        deps=bpy.context.evaluated_depsgraph_get()
        return {q.name:coords(q,deps) for q in o.hair}
    def max_error(values):
        return max(float(np.linalg.norm(v-o.original[name],axis=1).max()) for name,v in values.items())
    report['rest']=max_error(state())
    assert report['rest']<.0001
    report['drivers']={q.name:[f.driver.is_simple_expression for f in q.data.shape_keys.animation_data.drivers] for q in o.hair}
    print('DRIVERS',all(all(q) for q in report['drivers'].values()),flush=True)
    def run(t,s,b,deep):
        legato.settle(ctrl,s,b)
        bpy.context.view_layer.update()
        p=state()
        r=o.inspect(p,deep)
        maxroot=0.
        for n,v in p.items():
            raw=o.original[n]
            upper=raw[:,2]>144.5
            if upper.any():
                maxroot=max(maxroot,float(np.linalg.norm(v[upper]-raw[upper],axis=1).max()))
        r.update(pose=t,side=s,back=b,deep=deep,root_error=maxroot)
        print('STATE',t,s,b,np.round(r['travel'],3),r['hits'],r['folds'],r['loose'],r['min_bow'],flush=True)
        assert maxroot<.0001
        assert abs(r['travel'][0]-2.83*s)<.02
        report['states'].append(r)
        out.write_text(json.dumps(report,indent=1),encoding='utf8')
    times=[0.,.5]
    if 'timeline' in args:
        from legato.frames import timeline
        timeline(rig,ctrl,o,HERE/tag,'render' in args)
        times=[]
    if 'sweep' in args:
        times=[0.,.21,.359,.445,.5,.584,.663,.791,1.]
    for t in times:
        o.pose(rig,t)
        if t in (0.,.5):
            tests=[(s,b) for s in (0.,1.,-1.,.5,-.5) for b in (0.,1.)]
            if 'sweep' in args:tests=[(s,b) for s in (0.,1.,-1.,.2,-.2,.4,-.4,.6,-.6,.8,-.8) for b in (0.,.5,1.)]
        else:tests=[(1.,0.),(-1.,0.),(-1.,1.),(1.,1.),(.32,.12),(-.32,.12)]
        for s,b in tests:
            deep='deep' in args and t==.5 and abs(s)==1. and b in (0.,1.)
            run(t,s,b,deep)
        report['blockers']=[n for n,b,tree in o.obstacles]
    legato.settle(ctrl,0.,0.)
    bpy.context.view_layer.update()
    report['reset']=max_error(state())
    assert report['reset']<.0001
    out.write_text(json.dumps(report,indent=1),encoding='utf8')
    assert all(not (s['hits'] or s['folds'] or s['loose']) for s in report['states'])
