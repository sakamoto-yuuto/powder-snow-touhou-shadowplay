"""Calibrate a broad cloth response against the moving petticoat and actual thigh mesh."""
from cloth import *
slots={
'Y':[(251.6,.155),(252.255,.18),(252.89,.14),(293.45,.168),(335.2,.17),(367.15,.220),(373.03,.17),(380.65,.132)],
'R':[(193.29,.18),(193.91,.175),(194.56,.17),(195.15,.16),(195.83,.17),(247.11,.16),(298.02,.15),(336.46,.16),(381.1,.128)]
}
def flex(q,axes):
    result=q.copy()
    for i,amp in enumerate([.82,.53]):
        rotvec=np.stack((axes[...,1],np.zeros_like(axes[...,0]),-axes[...,0]),axis=-1)
        r=Rot.from_rotvec(rotvec*amp,degrees=True)*Rot.from_quat(q[...,i,:].astype(float),scalar_first=True)
        result[...,i,:]=r.as_quat(scalar_first=True)
    return result
def approach(tag,sk,q,axes):
    m=sk.copy();r=core.rig(tag);z=flex(q,axes)
    for k,j in enumerate((24,25)):
        p=np.eye(4);p[:3,:3]=Rot.from_quat(z[k].astype(float),scalar_first=True).as_matrix()
        m[j]=m[r.P[j]]@r.rest[j]@p@r.inv[j]
    return m
def fit(tag):
    x=candidate(tag);base=x['q'][:,24:26].copy()
    layer=group(tag,'petticoat');skin=group(tag,'skin');records=[]
    fn=np.zeros((N,2))
    for t,half in slots[tag]:
        mask=abs(T-t)<half+.048
        rows=[]
        for k in np.flatnonzero(mask):
            m,u=sample(T[k],tag)
            leg=narrow.evaluate(skin,m,u)
            test=lambda mat:narrow.intersect(leg,narrow.evaluate(layer,mat,u))
            gap,n,box=test(m)
            if n:
                c=x['world'][k];center=np.mean(box,axis=0)
                pos=(c[:3,:3].T@(center-c[:3,3]))[:2]-x['loc'][k,:2]
                rows.append((k,m,u,leg,unit(pos),n))
        if not rows:continue
        direction=unit(np.average([x[4] for x in rows],axis=0,weights=[x[5] for x in rows]))
        mid=np.mean([T[r[0]] for r in rows]);width=max(half,len(rows)/120+.05)
        # A broad pressure wave, with a slower return on release. No per-frame corrective chatter.
        pulse=np.exp(-.5*((T-mid)/np.where(T>mid,width*1.07,width))**2)
        pulse*=hold(T,mid-width*2.64,mid-width*1.91,mid+width*2.,mid+width*2.88)
        amp=.0
        for k,m,u,leg,_,n in sorted(rows,key=lambda x:-x[-1]):
            while amp<9.0:
                raised=approach(tag,m,base[k],amp*direction*pulse[k])
                gap,hits,box=narrow.intersect(leg,narrow.evaluate(layer,raised,u))
                if not hits:break
                amp+=.38
        amp+=.43
        fn+=amp*pulse[:,None]*direction[None]
        row=dict(mid=float(mid),width=float(width),angle=float(amp),direction=direction.tolist(),previous=len(rows))
        records.append(row)
        print(tag,round(mid,3),len(rows),direction.round(3),'amp',round(amp,3),flush=True)
    changed=np.flatnonzero(norm(fn)>1e-7)
    if len(changed):x['q'][changed,24:26]=flex(base[changed],fn[changed])
    assert np.max(abs(norm(x['q'])-1))<1e-5
    with np.load(HERE/'trial'/(tag+'.npz')) as z:d=dict(z)
    d['q']=x['q']
    np.savez_compressed(HERE/'trial'/(tag+'.npz'),**d)
    log(f'{tag} {len(records)} 次裙骨柔性回弹，最大等效幅度 {norm(fn).max():.2f}°，{len(changed)} 帧。')
    return records
if __name__=='__main__':
    log(f'PID {os.getpid()} python lift.py，在原始 body.py 后运行一次，CPU 1。')
    cast.feet=candidate
    obj={tag:fit(tag) for tag in 'YR'}
    (HERE/'trial'/'lift.json').write_text(json.dumps(obj,indent=1))
