"""Measure actual 60 Hz skinned shoe contacts and non-commuting limb motion."""
import json, sys, math, time
from pathlib import Path
from collections import Counter
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parents[1]/'look'),str(HERE.parent)]
from core import at, load, actors, rig, V, Rz
from race import run, twig
from race.steps import track

F0=25869
F1=26805
times=np.arange(F0,F1+1)/60
data={}


def audit(who,archive):
    p=[run(t,who) for t in times]
    m=load(actors[who]+'.npz')
    r=p[0].r
    x=np.array([q.l for q in p])
    skin=np.array([q.skin for q in p])
    pos=np.einsum('tbik,bk->tbi',skin[:,:,:3],np.c_[r.h,np.ones(len(r.h))])
    y=np.array([q.B[:,:3,:3] for q in p])
    delta=np.degrees(np.arccos(np.clip(.5*(np.einsum('tnij,tnij->tn',y[:-1],y[1:])-1),-1,1)))
    assert np.isfinite(skin).all() and np.allclose(np.asarray([q.world for q in p]),np.eye(4))
    if archive:
        np.savez_compressed(HERE/(who+'-check.npz'), time=times,skin=skin.astype('f4'))
    print(who,'poses',len(p))
    print('max change local degrees at 60 Hz')
    for j in (1,2,3,4,5,7,8,9,10,11,12,14,15,16,17,18,19,24,25,30):
        k=delta[:,j].argmax()
        print(f' {r.name[j]:12s} peak {delta[k,j]:5.1f}° @{times[k]:7.3f}  95% {np.quantile(delta[:,j],.95):.1f}°')
    assert np.isfinite(delta).all()
    err=[]
    spans=[]
    digits=[]
    floor=[]
    slide=[]
    two=[]
    direction=[]
    for side in ('L','R'):
        i=12 if side=='L' else 19
        j=next(j for j,name in enumerate(m['mesh_names']) if ('sole.'+side) in name)
        start,end=m['vert_offsets'][j:j+2]
        v=m['verts'][start:end]
        xyz=skin[:,i,:3,:3] @ v.T + skin[:,i,:3,3,None]
        minz=xyz[:,2,:].min(1)
        floor.append(minz)
        foot=track(who).feet[0 if i==12 else 1]
        intended=np.array([foot.at(t)[3] for t in times])
        err.append(np.abs(minz-intended))
        # Track the same material point during a roller step, choosing the
        # vertex in ground contact halfway between successive samples.
        rolling=[]
        fixed=[]
        for c in foot.c:
            if not times[0]<=c.t<times[-1]: continue
            q=np.nonzero((times>=c.t)&(times<=c.until))[0]
            if len(q)<2: continue
            centers=(times[q[1:]]+times[q[:-1]])/2
            marks=np.array([np.argmin(v@run(float(t),who).skin[i,2,:3]) for t in centers])
            delta_f=np.linalg.norm(xyz[q[:-1],:2,marks]-xyz[q[1:],:2,marks],axis=-1)
            rolling.extend(delta_f.tolist())
            mask=[abs(c.pitch(t))+abs(c.pitch(t+1/60))<1e-5 for t in times[q[:-1]]]
            fixed.extend(delta_f[mask].tolist())
            if c.run>.75:
                d=run(c.t,who)
                hip=track(who).path(c.t)[2]
                front=-Rz(hip)[:,1]
                direction.append([round(c.t,3),side,float((d.pt(i)-d.pt(31-i))@front),
                                   float((d.pt(9 if i==12 else 16)-d.pt(16 if i==12 else 9))@front)])
        slide.append([max(rolling),max(fixed)])
    floor=np.array(floor)
    err=np.array(err)
    print('actual min z',floor.min(),'error',err.max(),'ankle roll and flat slip cm/frame',slide)
    print('duration both airborne',np.sum(floor.min(0)>.01)/60)
    print('step check at contacts',len(direction),[row for row in direction if row[2]<=0 or row[3]>=0])
    print('ground travel cm',np.linalg.norm(x[1:,:2]-x[:-1,:2],axis=1).sum())
    print('touchdowns [t,side,ankle relative, wrist relative]',np.round([q[2:] for q in direction],1).tolist())
    for i in (11,18,8,15,9,16):
        dist=np.linalg.norm(np.diff(pos[:,i],n=2,axis=0),axis=1)
        print('sudden',r.name[i],round(dist.max(),2),round(times[dist.argmax()+1],4))
    knee=[]
    for i in (10,17):
        a=pos[:,i+1]-pos[:,i]
        b=pos[:,i+2]-pos[:,i+1]
        knee.append(np.degrees(np.arccos(np.sum(a*b,axis=1)/(np.linalg.norm(a,axis=1)*np.linalg.norm(b,axis=1)))))
    print('knee angles',np.min(knee),np.max(knee))
    index=np.argmax(delta.max(1))
    data[who]=dict(samples=len(p),lowest_z=float(floor.min()),max_error=float(err.max()),
        flight_seconds=np.sum(floor.min(0)>.01)/60,run_touchdowns=direction,slip_cm=slide,
        max_degrees_per_frame=float(delta.max()),fastest=r.name[delta[index].argmax()],
        distance_cm=float(np.linalg.norm(x[1:,:2]-x[:-1,:2],axis=1).sum()),
        span=[times[0],times[-1]],min_knee_angle=float(np.min(knee)),max_knee_angle=float(np.max(knee)))
    return p


if __name__=='__main__':
    prefix=sys.argv[1]
    pair={w:audit(w,'--mesh' in sys.argv) for w in 'GB'}
    for f in np.arange(round(444.9*60),round(445.51*60),2):
        g,b=pair['G'][f-F0],pair['B'][f-F0]
        s=twig(g)
        tip=at(s,(0,0,35.))
        hand=b.pt(16,b.r.h[49])
        stick=hand-s[:3,3]
        near=s[:3,3]+s[:3,2]*np.clip(s[:3,2]@stick,-6.,35.)
        print(f"{f/60:.3f} nearest branch to hand {np.linalg.norm(hand-near):5.2f} "
              f"tip {tip.round(1)} hand {hand.round(1)}")
    (HERE/(prefix+'-audit.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
