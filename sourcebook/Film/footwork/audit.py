"""Read the emitted matrices, check the actual shoe hulls and camera-space orientation."""
from staging import *
from scipy.optimize import linprog
KEY=(1,2,10,11,12,17,18,19,24,25)
def load(tag,root=ROOT/'trial'):
    g=rig(tag)
    with np.load(root/(tag+'.npz')) as a:d={k:a[k] for k in a.files}
    q=d['q'];world=d['world'].astype(float)
    assert q.shape==(27072,58,4) and d['loc'].shape==(27072,3) and world.shape==(27072,4,4)
    assert abs(norm(q)-1).max()<1e-6 and dot(q[:-1],q[1:]).min()>0
    spare=[i for i in range(58) if i not in KEY]
    assert (q[:,spare,0]==1.).all() and (q[:,spare,1:]==0.).all()
    initial=T<=ROUTE[tag][0][0]
    assert np.all(q[initial,:,0]==1.) and np.all(q[initial,:,1:]==0.) and np.all(d['loc'][initial]==0.)
    assert np.allclose(world@np.array([0,0,1,0]),[0,0,1,0])
    assert abs(np.linalg.det(world[:,:3,:3])-1).max()<1.e-6
    assert np.array_equal(d['bone_names'],g.names)
    h={0:d['loc'].astype(float)};m={0:np.broadcast_to(np.eye(3),(N,3,3))}
    for i in KEY:
        j=g.parents[i]
        b=g.names[i]
        h[i]=h[j]+m[j]@(g.h[b]-g.h[g.names[j]])
        local=g.R[b]@Rot.from_quat(q[:,i].astype(float),scalar_first=True).as_matrix()@g.R[b].T
        m[i]=m[j]@local
    W=world[:,:3,:3]
    h={j:mv(W,v)+world[:,:3,3] for j,v in h.items()}
    m={j:W@v for j,v in m.items()}
    feet=np.stack([h[12],h[19]],axis=1)
    err=norm(feet-d['ankle_world_cm']).max()
    assert err<.0001,err
    return SimpleNamespace(tag=tag,g=g,h=h,m=m,d=d,error=err,world=world)
def ground(actor):
    d=actor.d;floors=[];steps=[];arcs=[];results={}
    for j,i in enumerate((12,19)):
        shoe=shoes(actor.tag)[j]
        v=shoe['hull'];r=actor.m[i];h=actor.h[i]
        roof=[];idx=[]
        for k in range(0,N,512):
            z=r[k:k+512,2,:]@v.T+h[k:k+512,2,None]
            roof.append(z.min(1));idx.append(z.argmin(1))
        z=np.concatenate(roof)
        p=v[np.concatenate(idx)]
        pivot=.5*(p[1:]+p[:-1])
        vel=norm((mv(np.diff(r,axis=0),pivot)+np.diff(h,axis=0))[:,:2])*FPS
        floors.append(z);steps.append(vel)
    f=np.column_stack(floors);v=np.column_stack(steps)
    results['z_min_cm']=round(float(f.min()),8)
    results['largest_support_gap_cm']=round(float(f.min(1).max()),8)
    for eps in (.05,.25):
        eligible=(f[1:]<eps)&(f[:-1]<eps)&(T[1:,None]>ROUTE[actor.tag][0][0])
        moving=eligible&((abs(np.diff(d['foot_yaw_deg'],axis=0))+abs(np.diff(d['foot_pitch_deg'],axis=0)))>1.e-4)
        speeds=v[eligible]
        name=f'loaded_{int(eps*10_0)}'
        results[name]=dict(positions=int(eligible.sum()),p50_p95_peak=np.percentile(speeds,[50,95,100]).round(5).tolist(),
            active_roll=int(moving.sum()),rolling_p95_peak=np.percentile(v[moving],[95,100]).round(5).tolist())
        j=np.unravel_index(np.argmax(v*eligible),v.shape)
        print(actor.tag,eps,'peak @',round(float(T[j[0]]),3),j[1],f[j[0]:j[0]+2,j[1]].round(3),results[name])
    actor.floor=f;actor.speed=v
    return results
def clearance(a):
    # First reject disjoint footprints by an independent projection on each
    # shoe's transverse axis and on the line between the ankles.
    shoes0=shoes(a.tag)
    M0,M1=a.m[12],a.m[19]
    A,B=a.h[12],a.h[19]
    delta=A-B
    stage=a.d['yaw_deg']
    sig=np.column_stack([a.d['foot_pitch_deg'],a.d['foot_yaw_deg'],a.d['ankle_world_cm'].reshape(N,6)]).round(4)
    _,idx=np.unique(sig,axis=0,return_index=True)
    ids=idx.copy()
    axes=[M0[:,:,0],M1[:,:,0],unit(delta),M0[:,:,1],M1[:,:,1],M0[:,:,2],M1[:,:,2]]
    for axis in axes:
        if not len(ids):break
        ax=axis[ids];ax*=np.where(dot(delta[ids],ax)<0,-1.,1.)[:,None]
        sep=dot(delta[ids],ax)
        for i,mul in enumerate([1,-1]):
            u=mv(tr([M0,M1][i][ids]),ax)*mul
            sep+=np.concatenate([(x@shoes0[i]['hull'].T).min(1) for x in np.array_split(u,max(1,len(u)//512))])
        ids=ids[sep<.0001]
    candidates=len(ids);bad=[]
    if candidates:
        hulls=[ConvexHull(x['hull']).equations for x in shoes0]
        for k in ids:
            eq=[]
            for j,i in enumerate([12,19]):
                n=hulls[j][:,:3]@a.m[i][k].T
                b=hulls[j][:,3]-n@a.h[i][k]
                eq.append(np.column_stack([n,b]))
            planes=np.vstack(eq)
            r=linprog([0,0,0,1],A_ub=np.column_stack([planes[:,:3],-np.ones(len(planes))]),
                b_ub=-planes[:,3],bounds=[(None,None)]*4,method='highs')
            assert r.success
            if r.fun<0:bad.append((round(float(T[k]),4),round(float(r.fun),4)))
    print(a.tag,'possible contacts',candidates,'collisions',len(bad),'worst',sorted(bad,key=lambda x:x[1])[:5])
    return dict(foot_pairs=len(idx),narrow_tests=candidates,overlap=bad)
def main():
    note(f'PID {os.getpid()} python audit.py > audit.log，脚底实测与回读。')
    metrics={}
    pts={}
    for tag in 'YR':
        a=load(tag)
        print(tag,'error',a.error)
        m=ground(a);s=clearance(a)
        metrics[tag]=dict(support=m,overlap=s,ankle_error_cm=float(a.error))
        pts[tag]=a.h[0]
        note(f'{tag} 支持面最低 {m["z_min_cm"]}cm，最大腾空 {m["largest_support_gap_cm"]}cm，鞋间凸包冲突 {len(s["overlap"])} 组，踝点误差 {a.error:.7f}cm。')
    D=norm(pts['Y']-pts['R'])
    metrics['root_separation_cm']=float(D.min())
    print('root gap',D.min(),'at',T[D.argmin()])
    (ROOT/'trial'/'geometry.json').write_text(json.dumps(metrics,indent=2))
if __name__=='__main__':main()
