"""Finite shoe pressure correction to the heel and toe rolling arc on hard ground."""
from check import *
import audit

def correction(j,pitch):
    ss=surface(j);d=geo();name='Slip-on · sole.'+'LR'[j]
    vv=d['verts'][audit.meshindex('G',name,d)].astype(float)-human().H[[12,19][j]]
    # Effective radius of a sole with a 1.4 mm compliant skin, blended with the rigid hull.
    stages=np.array_split(ss.angles,24)
    increments=[]
    for values in stages:
        radius=-rx(values)[:,2,1:]@vv[:,1:].T
        diff=radius.max(1,keepdims=True)-radius
        weight=np.exp(-diff/.14)
        increments.append((diff*weight).sum(1)/weight.sum(1))
    offset=cumulative_trapezoid(np.concatenate(increments)*.51,np.deg2rad(ss.angles),initial=0.)
    offset-=np.interp(0.,ss.angles,offset)
    return np.interp(pitch,ss.angles,offset)
def adjust(src):
    a=solved(src);out={key:value.copy() for key,value in src.items()}
    for j,(k,l,f) in enumerate([(10,11,12),(17,18,19)]):
        hip=a.pos[:,k];knee=a.pos[:,l].copy();old=a.pos[:,f].copy()
        w=a.skinmat[:,f,:,:3].astype(float)
        angle=np.rad2deg(np.arctan2(w[:,2,1],w[:,2,2]))
        offset=correction(j,angle)*window(413.25,413.36,419.10,419.22)
        use=np.abs(offset)>1.e-7
        aim=old+offset[:,None]*mv(w@rx(-angle),Y)
        aa=norm(knee-hip);bb=norm(old-knee)
        new=unit(aim-hip);d=norm(aim-hip)
        assert (aa+bb-d>0).all()
        axis=unit(old-hip)
        front=unit((knee-hip)-dot(knee-hip,axis)[:,None]*axis)
        pole=unit(front-dot(front,new)[:,None]*new)
        along=(aa*aa-bb*bb+d*d)/(2*d)
        edge=hip+new*along[:,None]+pole*np.sqrt(np.maximum(0,aa*aa-along**2))[:,None]
        pivot=unit(np.cross(pole,new))
        rest=a.world[:,f].copy()
        a.target(a.names[k],fk.aim(edge-hip,pivot));a.target(a.names[l],fk.aim(aim-edge,pivot));a.target(a.names[f],rest)
        for bone in [k,l,f]:
            q=quat(a.q[:,bone]);q*=np.sign(dot(q,out['g'][:,bone]))[:,None]
            out['g'][use,bone]=q[use]
        print('leg',j,'offset cm',np.max(abs(offset)),'knee cm',norm(a.pos[:,l]-knee).max())
    return out
if __name__=='__main__':
    log(f'本机 CPU PID {os.getpid()} python -B pressure.py，压力圆弧折算并回读 audit.contacts，原 walk 不动。')
    src=dict(np.load('walk.npz'));fixed=adjust(src)
    before=solved(src);a=solved(fixed)
    for k in ['g_loc']:assert np.array_equal(src[k],fixed[k])
    mask=[j for j in range(58) if j not in bones[2:]]
    assert np.array_equal(src['g'][:,mask],fixed['g'][:,mask])
    dq=norm(fk.rotvec(tr(before.q)@a.q))
    print('max angle diff',dq.max(),'ankle max',norm(a.ankle-before.ankle).max())
    assert dq.max()<.4
    new=audit.contacts(audit.poseq(fixed,'G'))
    print('new',new)
    assert new['p95_slip_cm_s']<.05 and new['max_sole_z_cm']<.0003
    path=here/'walk2.npz'
    if path.exists():
        assert all(np.array_equal(np.load(path)[key],value) for key,value in fixed.items())
        log('walk2.npz 与重算完全一致，保留已发布文件。');sys.exit(0)
    np.savez_compressed(path,**fixed)
    log(f'已锁定 walk2.npz，SHA256 {digest(path)}，audit.py {new}，后续复核 joint3 + walk2。')
