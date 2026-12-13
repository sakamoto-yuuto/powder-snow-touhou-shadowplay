"""Reproject a shoe contact back into the original pram-lane art plate (1920x1080)."""
from common import *
sys.path.insert(0,str(HERE.parent.parent/'qa'/'motion-base'))
import core,duets,stride_shots
from types import SimpleNamespace
def capture_camera(sl,i,new):
    t=(i+9586)/60.
    k=core.byname['stop']
    u=i/(k.duration-1)
    deltas={}
    def fakeart(name,**kwargs):
        deltas.update(kwargs)
        return None
    def fakecamera(*args):
        deltas['m']=core.camera(*args)
        raise StopIteration()
    stage=stride_shots if new else duets
    prev=(stage.walking,stage.camera)
    stage.walking=lambda t,clip:core.Pose('T',sl.a['q'][i],sl.a['loc'][i])
    stage.camera=fakecamera
    d=SimpleNamespace(n='stop',u=u,t=t,v=core.ease(u),a=core.arc(u),art=fakeart)
    try:(stage.profile if new else stage.reflection)(d)
    except StopIteration:pass
    finally:stage.walking,stage.camera=prev
    return deltas['m'],deltas['pan'],deltas['zoom']
def drift(new,tolerance=.00001):
    sl=Study('lane',HERE if new else HERE.parent)
    cam,pan,lens=map(np.stack,zip(*[capture_camera(sl,i,new) for i in range(len(sl.h))]))
    steps=[]
    for j,b in enumerate((12,19)):
        support=sl.a['sole_cm'][:,j]<.05
        flat=abs(sl.m[:,b,2,2]-1.)<tolerance
        points=sl.h[:,b]+mv(sl.m[:,b],np.broadcast_to([0.,-5.,-8.35],sl.h[:,b].shape))
        screen=np.array([core.project(m,p) for m,p in zip(cam,points)])
        raw=(screen-.5)*[1920,1080]/lens[:,None]
        # art/winter_ink.py plate() translates the pram-lane base by -76*pan.
        raw[:,0]+=pan*76.
        for l,r in support_runs(support&flat):
            if l>246:continue
            excursion=np.linalg.norm(np.ptp(raw[l:r],axis=0))
            # Separate the camera-only error from small real rubber motion during heel roll.
            anchor=points[(l+r)//2].copy();anchor[2]=0.
            pin=(np.array([core.project(m,anchor) for m in cam[l:r]])-.5)*[1920,1080]/lens[l:r,None]
            pin[:,0]+=pan[l:r]*76.
            change=np.linalg.norm(np.ptp(pin,axis=0))
            steps.append(dict(side='LR'[j],start=l,end=r-1,range_px=round(float(excursion),5),fixed_pin_px=round(float(change),8)))
    return steps
def support_runs(mask):return support.runs(mask)
if __name__=='__main__':
    original=drift(False);updated=drift(True)
    flat_old=drift(False,1e-10);flat_new=drift(True,1e-10)
    result=dict(original=original,stride=updated,strict_original=flat_old,strict_stride=flat_new)
    (HERE/'projection.json').write_text(json.dumps(result,indent=2))
    assert len(updated)>=4 and max(r['range_px'] for r in updated)<.2
    assert len(flat_new)>=4 and max(r['range_px'] for r in flat_new)<.05
    assert max(r['fixed_pin_px'] for r in updated)<.00001
    log(f'巷道与灯柱图层对齐后，1920x1080 平脚支撑区间最大漂移 {max(r["range_px"] for r in original)} → {max(r["range_px"] for r in updated)} 像素。')
