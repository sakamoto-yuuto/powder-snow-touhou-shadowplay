"""Numerical checks with the production rig, full hand clouds and sole meshes."""
from stride import *
import audit,contact_motion,json
from scipy.spatial import cKDTree
from grip import diskdist
from contextlib import redirect_stdout
from datetime import datetime

def verify(name):
    # Redirect generated reports to this directory only. Resolve the source NPZ
    # from the film's data root exactly as the production loader does.
    stem=Path(name).stem
    class Scoped:
        def __truediv__(self,filename):
            if filename=='measure.json':return here/(stem+'-audit.json')
            return here.parent/filename
    audit.home=Scoped()
    audit.main('acting/'+name)
    contact_motion.scan('acting/'+name)
    q=read('medallion/acting/'+name)
    R=q['medal'][:,:3,:3]; p=q['medal'][:,:3,3]
    for r in 'BG':
        a=poseq(q,r)
        if r=='B':windows=[(433.49,434.55),(434.56,440.65),(440.66,441.45),(441.46,442.7)]
        else:windows=[(406,425.67),(425.68,426.45),(426.46,427.72),(427.74,434.39),(434.4,435.5)]
        for s,t in sides:
            for begin,end in windows:
                d=[];h=[];w=[];time=[]
                for i in np.arange(round((begin-406)*60),round((end-406)*60)+1,2 if end-begin<1.5 else 7):
                    pose=audit.core.Pose(r,q[r.lower()][i],a.loc[i])
                    vp=audit.handcloud(pose,t[1],3)
                    v=(vp-p[i])@R[i]
                    d.append(diskdist(v).min())
                    h.append(cKDTree(vp).query(q['cord'][i])[0].min())
                    w.append(norm(rotvec(a['hand'+t][i])))
                    time.append(T[i])
                assert min(d)>-.093,(r,t,begin,min(d),time[np.argmin(d)])
                print(r,t,begin,'disk min/max %.3f @%.3f / %.3f @%.3f; cord %.3f @%.3f; wrist median/max %.1f/%.1f @%.3f'%(min(d),time[np.argmin(d)],max(d),time[np.argmax(d)],min(h),time[np.argmin(h)],np.median(w),max(w),time[np.argmax(w)]))
if __name__=='__main__':
    from clearance import log
    import os
    name=sys.argv[1]
    log(f'CPU PID {os.getpid()} {sys.executable} {" ".join(sys.argv)}，输出 {here/(Path(name).stem+"-audit.log")}，勿停。')
    with open(here/(Path(name).stem+'-audit.log'),'w',encoding='utf8') as f,redirect_stdout(f):
        verify(name)
    log(f"PID {os.getpid()} 完成 {name} 审核。下一步复核报告。")
