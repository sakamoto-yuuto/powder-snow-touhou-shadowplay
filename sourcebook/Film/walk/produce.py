"""Per-joint local basis output, independent from scene objects or any action."""
from posture import *
from scipy.optimize import least_squares
from release_camera import ADULT
from scipy.ndimage import gaussian_filter1d
def periodic(x):
    mixin=ramp(np.arange(len(x)),0,len(x)-1)
    x=x-mixin.reshape((-1,)+(1,)*(x.ndim-1))*(x[-1]-x[0])
    y=gaussian_filter1d(x[:-1],1.2,axis=0,mode='wrap')
    return np.concatenate([y,y[:1]],axis=0)
def loop_idle(g,a,m,loc):
    h=fk(g,m)
    n=len(loc)
    stakes={s:(h['foot'+s]+loc)[0].copy() for s in ['.L','.R']}
    for b in g.names[1:20]:
        if not b.startswith('foot.'):m[b]=matclean(periodic(m[b]),0)
        else:m[b][:]=m[b][0]
    loc[:]=periodic(loc)
    for b in ("chest","clav.L","clav.R"):a.r[b]=matclean(periodic(a.r[b]),0)
    hands_on_coat(g,a,m)
    for s in ['.L','.R']:support.ik(g,m,s,loc,np.broadcast_to(stakes[s],loc.shape),np.ones(n))
    loc[:,:2]-=loc[0,:2].copy()
def gesture(g,a,m):
    # The rest phalanges have a natural curl. Deflect in the resting palm plane.
    k=60*a.t
    for s,side in [('.L',1),('.R',-1)]:
        if a.slug=='throw':
            if s=='.R':
                grip,fan=curve(k,[(0,.14,.05),(16,.23,.02),(30,.50,0),(46,.75,0),(58,.90,0),
                    (68,.8,0),(71,.58,.04),(73,.25,.38),(75,0,.97),(76,-.09,1),(78,-.08,.84),
                    (84,.02,.45),(94,.10,.18),(116,.09,.14),(146,.2,.1),(168,.18,.09)]).T
            else:
                grip,fan=curve(k,[(0,.15,.08),(20,.25,.02),(30,.42,.01),(38,.57,0),(49,.92,0),
                    (52,.95,0),(58,.68,.04),(65,.29,.21),(77,.03,.5),(90,-.03,.51),(116,-.04,.42),
                    (124,.05,.34),(146,.18,.12),(168,.14,.09)]).T
        else:
            grip=np.full_like(k,.10)
            fan=np.zeros_like(k)
        hand='hand'+s
        across=unit(g.h['little.01'+s]-g.h['index.01'+s])
        palm=-side*unit(np.cross(g.d[hand],across))
        ray=unit(g.d[hand])
        for ind,stem in enumerate(('thumb','index','middle','ring','little')):
            if ind==0:
                angles=(17.,12.,18.)
                spread=-21.
            else:
                angles=(48.,51.,22.)
                spread=(-12.,-3.,4.,13.)[ind-1]
            # The index releases slightly earlier. Only change this during the throw.
            early=grip if a.slug!='throw' or s=='.L' else np.interp(k+(.45 if ind<3 else -.15),k,grip)
            for j in range(3):
                b=stem+'.0'+str(j+1)+s
                par=g.parent[b]
                if ind:
                    amount=early*angles[j]-fan*(1.,8.,8.)[j]
                    amount+=np.maximum(early,0.)*(ind-2.)*1.6
                    flexaxis=side*across
                else:
                    # Flex and oppose the thumb slightly when the hand closes.
                    flexaxis=unit(-side*ray+side*.28*across)
                    amount=early*angles[j]
                rot=Rot.from_rotvec(np.deg2rad(amount)[:,None]*flexaxis).as_matrix()
                if j==0:
                    # In the resting palm plane the little finger opens outward.
                    angle=fan*spread
                    if ind==0:angle+=early*24.
                    rot=Rot.from_rotvec(np.deg2rad(-side*angle)[:,None]*palm).as_matrix()@rot
                m[b]=m[par]@rot
def exportbasis(g,m):
    q=bindbasis(g,m)
    for i,b in enumerate(g.names[20:],20):
        if b not in m:continue
        par=g.parent[b]
        rel=g.R[b].T@tr(m[par])@m[b]@g.R[b]
        r=Rot.from_matrix(rel).as_quat(scalar_first=True)
        r[1:]*=np.cumprod(np.where(dot(r[:-1],r[1:])<0,-1.,1.))[:,None]
        q[:,i]=r
    return q
def decode(g,q,loc):
    q=q.astype(float)
    rotations=Rot.from_quat(q.reshape((-1,4)),scalar_first=True).as_matrix().reshape(q.shape[:2]+(3,3))
    m=np.empty_like(rotations)
    h=np.empty(q.shape[:2]+(3,),float)
    for j,b in enumerate(g.names):
        parent=g.parents[j]
        if j==0:
            m[:,j]=g.R[b]@rotations[:,j]@g.R[b].T
            h[:,j]=loc
        else:
            m[:,j]=m[:,parent]@g.R[b]@rotations[:,j]@g.R[b].T
            h[:,j]=h[:,parent]+m[:,parent]@(g.h[b]-g.h[g.names[parent]])
    return h,m
def camera(g,h,m):
    # Match the visible palm at the reference instant rather than the shorter rigs' wrists.
    j=g.names.index('hand.R');head=g.names.index('head');idx=76
    T=np.arange(len(h))
    yaw0,b,H,D,u,v=curve(T,ADULT).T
    anchor=h[:,head]+m[:,head]@(Z*9.9)
    palm=h[:,j]+m[:,j]@(g.d['hand.R']*.67)
    H*=1.12;D*=1.155
    def fit(x):
        a,b=x
        right=rz(a)@X
        fwd=rz(a)@Y*np.cos(np.deg2rad(b))+Z*np.sin(np.deg2rad(b))
        up=np.cross(right,fwd)
        delta=palm[idx]-anchor[idx];z=D[idx]+delta@fwd
        W=H[idx]*16/9.
        return [.5+(u[idx]-.5+delta@right/W)*D[idx]/z-.397,
            .5+(v[idx]-.5-delta@up/H[idx])*D[idx]/z-.473]
    angle=least_squares(fit,[-11.,2.0]).x
    amp=ramp(T,47,76)*ramp(T,95,76)
    ang=yaw0+(angle[0]-yaw0[idx])*amp
    pitch=b+(angle[1]-b[idx])*amp
    right=rz(ang)@X
    fwd=(rz(ang)@Y)*np.cos(np.deg2rad(pitch))[:,None]+Z*np.sin(np.deg2rad(pitch))[:,None]
    up=np.cross(right,fwd)
    eye=anchor-D[:,None]*fwd-((u-.5)*H*16/9)[:,None]*right-((.5-v)*H)[:,None]*up
    def uvz(point):
        delta=point-eye;z=dot(delta,fwd)
        return np.column_stack((.5+dot(delta,right)*D/H*9/16/z,.5-dot(delta,up)*D/H/z,z))
    camera=dict(eye=eye,forward=fwd,right=right,up=up,yaw_deg=ang,pitch_deg=pitch,
        vfov_deg=np.rad2deg(2*np.arctan(H/(2*D))),focal=D/H,reference_s=442.567+T/60.)
    for name,point in [('palm.R',palm),('crown',anchor)]+[('toe'+s,h[:,i]+m[:,i]@g.d['foot'+s]) for s,i in [('.L',12),('.R',19)]]:
        camera[name+'_uvz']=uvz(point)
    return camera
def build(slug,out):
    g,a,m,loc=adapt(slug)
    if slug=='idle':loop_idle(g,a,m,loc)
    gesture(g,a,m)
    q=exportbasis(g,m)
    loc=loc.astype('f4');h,M=decode(g,q,loc)
    head={n:h[:,i] for i,n in enumerate(g.names)};rest={n:M[:,i] for i,n in enumerate(g.names)}
    p,pts,d,f,zone=feet(g,rest,loc)
    foot=p
    slip=norm(d[:,:,:2])*60
    active=(f[1:]<.25)&(f[:-1]<.25)
    stats=np.percentile(slip[active],[50,95,100])
    code,start,end=NAMES[slug]
    meta=dict(q=q,loc=loc,bone_names=np.array(g.names),fps=np.array(60),start_s=np.array(start,float),duration_s=np.array(end-start,float),
        source=np.array(code),source_time_s=a.source_time,source_angle_deg=np.array(a.shift),sole_cm=f.astype('f4'),foot_cm=foot.astype('f4'),
        sole_velocity_cm_s=slip.astype('f4'),sole_center_cm=(pts*zone[...,None]).sum(2).astype('f4'),loop=np.array(slug=='idle'))
    if slug=='throw':
        c=camera(g,h,M);meta.update(c)
        meta.update(release_frame=np.array(76),hold_index=np.array(json.loads((P/'medal'/'holds.json').read_text())['medal_throw']['sample_at_60_hz']+[168]))
        np.savez_compressed(out/'cameras.npz',**{'medal_throw_T_'+k:v for k,v in c.items()})
        print('76',*[str(c[k][76]) for k in ('palm.R_uvz','yaw_deg','pitch_deg','vfov_deg')])
    np.savez_compressed(out/(slug+'.npz'),**meta)
    note(f'{slug} N={len(q)}，起点 {loc[0].round(2).tolist()} 终点 {loc[-1].round(2).tolist()}，p50/95/max={stats.round(3).tolist()}cm/s，minZ={f.min():.6f}cm，peak gap={f.min(1).max():.4f}cm。')
if __name__=='__main__':
    out=ROOT/'trial';out.mkdir(exist_ok=True)
    note(f'PID {os.getpid()} python produce.py > produce.log，仅临时目录 trial/，本地 3 线程。')
    for n in sys.argv[1:] or NAMES:build(n,out)
    note('首次数值资产写入 trial。下一步三角形剪影与缓动检查。')
