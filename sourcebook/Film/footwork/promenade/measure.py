from body import *
import audit
from types import SimpleNamespace
from scipy.optimize import linprog
ranges={'Y':[(251.05,255.25),(291.25,302.5),(323.75,343.5),(360.2,390.)],
        'R':[(192.65,198.),(244.,255.25),(291.25,302.5),(323.75,343.5),(360.2,390.)]}
def affected_frames(tag):
    a=np.zeros(N,bool)
    for t0,t1 in ranges[tag]:a|=(T>=t0)&(T<t1)
    return np.flatnonzero(a)
def fk(tag,m):
    g=core.rig(tag)
    h={};rot={};skin={}
    for j in [0,1,2,10,11,12,17,18,19,24,25]:
        b=np.broadcast_to(np.eye(4),(N,4,4)).copy()
        b[:,:3,:3]=Rot.from_quat(m['q'][:,j].astype(float),scalar_first=True).as_matrix()
        if j==0:b[:,:3,3]=m['loc']
        p=m['world'].astype(float) if j==0 else skin[g.P[j]]
        skin[j]=p@(g.rest[j]@b@g.inv[j])
        h[j]=skin[j][:,:3,:3]@g.h[j]+skin[j][:,:3,3]
        rot[j]=skin[j][:,:3,:3]
    return SimpleNamespace(tag=tag,g=g,h=h,m=rot,skin=skin,d=m,world=m['world'])
def safecontacts(a):
    # Every affected position with an actual shoe clearance below 0.1 mm undergoes a 3D hull test.
    tag=a.tag;ss=shoes(tag);idx=affected_frames(tag);ids=idx
    delta=a.h[12]-a.h[19]
    axes=[a.m[k][:,:,d] for k in [12,19] for d in range(3)]+[unit(delta)]
    gap=np.full(N,-999.);gap[idx]=-500.
    for ax in axes:
        if not len(ids):break
        x=ax[ids]
        x*=np.where(dot(delta[ids],x)<0,-1.,1.)[:,None]
        sep=dot(delta[ids],x)
        for j,k in enumerate([12,19]):
            u=mv(tr(a.m[k][ids]),x)*(1-2*j)
            sep+=np.concatenate([(v@ss[j]['hull'].T).min(1) for v in np.array_split(u,max(1,len(u)//512))])
        gap[ids]=np.maximum(gap[ids],sep)
        ids=ids[sep<.0001]
    hits=[]
    if len(ids):
        planes=[st.ConvexHull(sh['hull']).equations for sh in ss]
        for i in ids:
            eq=[]
            for j,k in enumerate([12,19]):
                n=planes[j][:,:3]@np.linalg.inv(a.m[k][i]);b=planes[j][:,3]-n@a.h[k][i]
                eq.append(np.column_stack([n,b]))
            eq=np.vstack(eq)
            opt=linprog([0.,0.,0.,1.],A_ub=np.column_stack([eq[:,:3],-np.ones(len(eq))]),b_ub=-eq[:,3],bounds=[(None,None)]*4,method='highs')
            assert opt.success
            if opt.fun<0:hits.append((round(float(T[i]),5),round(float(opt.fun),5)))
    return hits
def peaks(z,n=4,r=21):
    z=np.asarray(z).copy();out=[]
    for j in range(n):
        i=z.argmax();out.append((round(float(T[i]),4),round(float(z[i]),5)));z[max(0,i-r):i+r]=0
    return out
def test(tag):
    m=dict(np.load(HERE/'trial'/(tag+'.npz')))
    a=fk(tag,m);report={}
    err=norm(np.stack([a.h[12],a.h[19]],axis=1)-m['ankle_world_cm'])
    print(tag,'ankles',peaks(err.max(1)))
    report['anchor_errors']=peaks(err.max(1))
    report['ground']=audit.ground(a)
    print(tag,'floor',peaks(abs(a.floor.min(1))))
    report['ground']['max_error_at']=peaks(abs(a.floor.min(1)))
    hits=safecontacts(a);report['intersect']=hits
    print('shoe intersections',tag,len(hits),hits[:3],hits[-3:])
    q=m['q'].astype(float)
    omega=2*np.rad2deg(np.arccos(np.clip(dot(q[:-1],q[1:])/norm(q[:-1])/norm(q[1:]),-1.,1.)))*60.
    mask=np.zeros(N,bool);mask[affected_frames(tag)]=True
    print(tag,'ang rates')
    for j in [1,2,10,11,12,17,18,19,24,25]:
        v=omega[:,j]*mask[:-1]
        report[str(j)]=peaks(v)
        print(j,peaks(v,3))
    for j in range(1,4):
        dv=np.diff(a.h[1],axis=0,n=j)*60**j
        report['rootD'+str(j)]=peaks(norm(dv)*mask[:-j])
        print('root',j,report['rootD'+str(j)])
    arc_areas=dict()
    for ev in sequence(tag):
        window=(T>=ev.start)&(T<=ev.finish)
        body=a.h[1][window]
        maxz=float(np.ptp(body[:,2]))
        peak=float(np.max(abs(np.diff(body[:,2]))*60))
        speed=float(np.max(norm(np.diff(body,axis=0))*60))
        arc_areas[ev.title]=[round(maxz,2),round(peak,2),round(speed,2),round(float(abs(omega[window[:-1],:]).max()),2)]
    report['arc']=arc_areas
    print('height, lift, velocity, angular',arc_areas)
    log(f'{tag} FK 交线 {len(hits)} 帧，最大鞋底误差 {abs(a.floor.min(1)).max():.6f}cm，承重区峰速 {report["ground"]["loaded_25"]["p50_p95_peak"][-1]}cm/s，下一步按时段定位。')
    return report
if __name__=='__main__':
    log(f'PID {os.getpid()} python measure.py，CPU 2，完整矩阵与刚性鞋凸包。')
    reports={k:test(k) for k in 'YR'}
    (HERE/'trial'/'metrics.json').write_text(json.dumps(reports,indent=1))
