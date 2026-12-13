"""Two actors in one datablock namespace. Verify mirrored controls, spacing and independence."""
import sys,time
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from quality import *

def other():
    obs=[]
    for name in ['portrait','gaze','kanade','portamento','minuet','fingers']:
        m=importlib.import_module(name)
        before=set(bpy.data.objects)
        m.build('R')
        for ob in sorted(set(bpy.data.objects)-before,key=lambda o:o.name):
            ob['section']='hair' if name=='kanade' else name
            obs.append(ob)
    bpy.context.view_layer.update()
    rig=orchestra.attach('R',obs)
    mic=solo.equip('R',obs,rig)
    assert len(mic)==11
    return rig,obs,mic

def extent(objs,sign):
    dg=bpy.context.evaluated_depsgraph_get()
    top=-1.e5;key=''
    for ob in objs:
        if ob.type not in ('MESH','CURVE') or ob.hide_render:continue
        ev=ob.evaluated_get(dg)
        bound=max((ev.matrix_world@Vector(v)).x*sign for v in ev.bound_box)
        if bound<=top:continue
        v,_=data(ob,dg)
        if not len(v):continue
        m=float(np.max(v[:,0]*sign))
        if m>top:key=ob.name;top=m
    return top,key

def lipcontrols(role,value):
    ctrl=bpy.data.objects[role+'.Voice']
    ctrl['Open']=float(value)
    ctrl['Round']=.16
    ctrl['Smile']=.35
    ctrl.update_tag()

def main():
    assert ROLE=='Y'
    y,yo,ym=create(True)
    r,ro,rm=other()
    assert set(ym).isdisjoint(rm) and all(o.name.startswith('Y.Solo.') for o in ym)
    assert all(o.name.startswith('R.Solo.') for o in rm)
    assert ym[0].parent.name=='Y.Fingers.L' and rm[0].parent.name=='R.Fingers.R'
    entrance=68.
    y.location=(-entrance*.5,0.,0.)
    r.location=(entrance*.5,0.,0.)
    r.scale=(1.025,)*3
    bpy.context.view_layer.update()
    rows=[]
    for t in [0.,.05,.1,.15,.2,.235,.27,.31,.35,.4,.45,.5,.55,.6,.65,.7,.75,.8,.9,1.]:
        # A slight lead in R verifies that the other performance is left alone.
        yr=state(r,rm[0])
        lipcontrols('Y',.61 if .32<t<.68 else 0.)
        solo.perform(y,t)
        assert np.array_equal(yr,state(r,rm[0]))
        yy=state(y,ym[0])
        lipcontrols('R',.52 if .30<t<.67 else 0.)
        tr=min(1.,t+.019*sin(t*pi))
        solo.perform(r,tr)
        assert np.array_equal(yy,state(y,ym[0]))
        yx,yn=extent(yo+ym,1)
        rx,rn=extent(ro+rm,-1)
        row=dict(y=t,r=tr,left=yn,right=rn,gap_cm=-rx-yx)
        rows.append(row)
        say('stage',row)
        if t in [0.,.5]:
            camera=(1180,660,(0.,0.,117. if not t else 133.),107. if not t else 71.,266.,0,2,1)
            card(yo+ym+ro+rm,[camera],tag+str(round(100*t)))
    summary=dict(samples=len(rows),spacing_cm=entrance,scale_R=1.025,min_clearance_cm=min(q['gap_cm'] for q in rows),
        lift_clearance_cm=min(q['gap_cm'] for q in rows if .4<=q['y']<=.6))
    say('summary',summary)
    (here/(tag+'.json')).write_text(json.dumps(dict(summary=summary,rows=rows),indent=2),encoding='utf8')
    assert summary['min_clearance_cm']>0.

if __name__=='__main__':main()
