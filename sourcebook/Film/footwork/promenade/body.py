"""Retarget lower limbs to shoe contacts, with bend reserve and asymmetric weight transfer."""
from flight import *
from scipy.ndimage import maximum_filter1d
from staging import orient
import hashlib
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
@lru_cache(None)
def still(tag):
    z=np.zeros(N);p=SimpleNamespace(pose=np.zeros((N,3)),walking=z,spin=z,phrasing=np.zeros((N,7)))
    return dance.music(tag,p)
def position(tag,g,p):
    hip,spine,stand,active=still(tag);loc=stand.copy()
    w=p.walking;turn=p.ph[:,4];spin=p.spin;walk=p.ph[:,3]
    ax=gf(np.gradient(p.pose[:,2])*60,3.84)
    vel=gf(np.gradient(p.pose[:,:2],axis=0)*60,3.8,axis=0)
    front=mv(rz(-p.pose[:,2])[:,:2,:2],vel)
    loc[:,0]=stand[:,0]*(1-.90*w)+gf(p.ph[:,0],4.32)+p.ph[:,8]
    loc[:,1]=stand[:,1]*(1-.61*w)-.57*w+.0035*front[:,1]
    loc[:,2]=stand[:,2]-.13*w-.38*spin-.36*p.ph[:,6]-.58*p.ph[:,7]-p.ph[:,5]
    H=Rot.from_matrix(hip).as_euler('xyz',degrees=True)
    H[:,0]=H[:,0]*(1.-.83*w)-.67*walk+.08*turn-.18*p.ph[:,6]
    H[:,1]=H[:,1]*(1.-.92*w)+gf(p.ph[:,2],4.24)-.45*p.ph[:,8]
    H[:,2]=H[:,2]*(1.-.79*w)+gf(p.ph[:,1],3.72)+.009*ax
    hip=rz(H[:,2])@ry(H[:,1])@rx(H[:,0])
    # Sternum counters a small fraction of the pelvis, without opposing the pointing hand.
    spine=rz(-.29*p.ph[:,1]-.007*ax)@ry(-.21*p.ph[:,2]-.004*front[:,0])@rx(-.44*walk+.23*p.ph[:,6])@spine
    load=ramp(T,st.ROUTE[tag][0][0],st.ROUTE[tag][0][0]+.28)
    loc[:,:2]*=load[:,None]
    return hip,spine,loc,load
def garment(g,p,m,loc,active):
    az=p.pose[:,2];omega=gf(np.gradient(az)*60.,4.8)
    vel=gf(np.gradient(p.pose[:,:2]+mv(rz(az),loc)[:,:2],axis=0)*60.,4.8,axis=0)
    accel=gf(np.gradient(vel,axis=0)*60.,6.6,axis=0)
    local=mv(rz(-az)[:,:2,:2],accel)
    speed=mv(rz(-az)[:,:2,:2],vel)
    ease=gf(p.walking,3.6)
    lean=Rot.from_matrix(m['pelvis']).as_euler('xyz',degrees=True)
    roll=np.clip(.012*local[:,0]+.003*speed[:,0]+.003*omega,-2.7,2.7)
    pitch=np.clip(-.011*local[:,1]-.008*speed[:,1],-2.3,2.75)
    twist=np.clip(-.051*omega-.0039*gf(np.gradient(omega)*60.,5.),-11.5,11.5)
    for i,b in enumerate(('skirt.01','skirt.02')):
        strength=.54 if i==0 else .96;lag=4 if i==0 else 8
        x=gf(np.roll(pitch,lag),2.4+1.6*i)-.31*lean[:,0]
        y=gf(np.roll(roll,lag),2.8+1.6*i)-.31*lean[:,1]
        z=gf(np.roll(twist,lag),2.8+i)
        m[b]=m[g.parent[b]]@rz(active*strength*z)@ry(active*strength*y)@rx(active*strength*x)
def geometry(tag):
    g=rig(tag);p=choreograph(tag)
    hip,spine,loc,active=position(tag,g,p)
    m=dict(root=np.eye(3),pelvis=hip,spine=spine)
    W=rz(p.pose[:,2]);limb=[];allowed=[]
    for j,s in enumerate(('.L','.R')):
        tu='thigh'+s;sh='shin'+s;ft='foot'+s
        foot=mv(tr(W),p.feet[:,j]-np.column_stack([p.pose[:,:2],np.zeros(N)]))
        hinge=g.h['pelvis']+hip@(g.h[tu]-g.h['pelvis'])
        rel=foot-hinge
        aa=norm(g.d[tu]);bb=norm(g.d[sh])
        d=aa+bb-(.038+.128*active)
        extent=np.sqrt(np.maximum(0.,d*d-norm(rel[:,:2]-loc[:,:2])**2))
        allowed.append(extent+rel[:,2])
        limb.append((tu,sh,ft,foot,hinge,aa,bb))
    # Predict the low point ahead of foot strike, so the incoming knee keeps a finite angular velocity.
    ceiling=np.min(allowed,axis=0)
    cap=ceiling-.053
    z=-np.logaddexp(-loc[:,2]*5.25,-cap*5.25)/5.25
    q0=gf(z,4.18)
    deficit=np.maximum(0.,q0-ceiling)
    q0-=1.352*gf(maximum_filter1d(deficit,11),4.18)
    loc[:,2]=np.minimum(q0*active,ceiling)
    p.ceiling=ceiling;p.hipmat=hip
    for j,(tu,sh,ft,foot,hinge,aa,bb) in enumerate(limb):
        delta=foot-hinge-loc;D=norm(delta)
        assert D.max()<aa+bb-.001,(tag,sh,aa+bb,D.max(),T[D.argmax()],active[D.argmax()],ceiling[D.argmax()])
        axis=unit(delta)
        reach=(aa*aa-bb*bb+D*D)/(2*D)
        y=np.sqrt(np.maximum(0,aa*aa-reach*reach))
        rest=unit(g.d[tu]+g.d[sh])
        pole0=unit(g.d[tu]-dot(g.d[tu],rest)*rest)
        toe=p.theta[:,j]-p.pose[:,2];swivel=toe*.59+H_yaw(hip)*.41
        base=rz(swivel)
        pole1=base@unit(np.array([.024*(1-2*j),-1.,0.]))
        front=pole0+active[:,None]*(pole1-pole0)
        pole=unit(front-dot(front,axis)[:,None]*axis)
        knee=reach[:,None]*axis+y[:,None]*pole
        m[tu]=orient(base@unit(g.d[tu]),unit(knee))@base
        m[sh]=orient(base@unit(g.d[sh]),unit(delta-knee))@base
        m[ft]=rz(toe)@rx(p.pitch[:,j])
    garment(g,p,m,loc,active)
    q=np.zeros((N,58,4),np.float32);q[:,:,0]=1.
    for i in (1,2,10,11,12,17,18,19,24,25):
        b=g.names[i];parent=m[g.parent[b]]
        rel=g.R[b].T@tr(parent)@m[b]@g.R[b]
        qs=Rot.from_matrix(rel).as_quat(scalar_first=True)
        qs[1:]*=np.cumprod(np.where(dot(qs[:-1],qs[1:])<0,-1.,1.))[:,None]
        q[:,i]=qs
    q[active==0]=0.;q[active==0,:,0]=1.;loc[active==0]=0.
    world=np.repeat(np.eye(4)[None],N,axis=0)
    world[:,:3,:3]=W;world[:,:2,3]=p.pose[:,:2]
    return g,p,q,loc.astype('f4'),world.astype('f4')
def H_yaw(hip):
    return np.degrees(np.arctan2(hip[:,1,0],hip[:,0,0]))
def affected(tag,events):
    # Retain the already animated, quiet singing holds. Legs can be blended only on identical stage marks.
    wt=np.zeros(N)
    for ev in events:
        lead=.85;finish=.85
        if ev.title=='arrival' or ev.title=='cross' and tag=='Y':lead=0.
        k=ev.start;f=ev.finish
        if ev.title=='approach':k=292.83 if tag=='R' else 296.96; f=301.37
        if ev.title=='answer':k=292.30
        if ev.title=='from wing':k=245.30;f=251.10
        if ev.title=='face':k=338.48
        if ev.title=='face':f=342.45
        if ev.title=='turn away':k=324.78;f=329.27
        if ev.title=='rally':k=361.17;f=365.96;finish=.23
        if ev.title=='pass':f=338.53
        if ev.title=='answer':f=296.90
        if ev.title=='turn':k=375.58;f=387.09
        a=max(k-lead,192.65 if tag=='R' else 251.05)
        mask=(ramp(T,a,k) if k>a+.001 else (T>=k).astype(float))*(1-ramp(T,f,f+finish))
        wt=np.maximum(wt,mask)
    return wt
def anchor_blend(tag,combined,between):
    if not np.any(between):return
    g=rig(tag);q=combined['q'];ix=np.flatnonzero(between)
    def local(j):
        B=g.R[g.names[j]]
        return B@Rot.from_quat(q[ix,j].astype(float),scalar_first=True).as_matrix()@B.T
    def setq(j,m):
        B=g.R[g.names[j]]
        new=Rot.from_matrix(B.T@m@B).as_quat(scalar_first=True)
        q[ix,j]=new*np.sign(dot(new,q[ix,j]))[:,None]
    parent=local(1)
    mats=combined['world'][ix].astype(float)
    for jj,(a,b,c) in enumerate([(10,11,12),(17,18,19)]):
        t=parent@local(a);s=t@local(b);f=s@local(c)
        A=g.h['pelvis']+parent@(g.h[g.names[a]]-g.h['pelvis'])+combined['loc'][ix].astype(float)
        target=mv(tr(mats[:,:3,:3]),combined['ankle_world_cm'][ix,jj]-mats[:,:3,3])
        d=target-A;D=norm(d)
        aa=g.d[g.names[a]];bb=g.d[g.names[b]]
        ahead=(norm(aa)**2-norm(bb)**2+D**2)/(2*D)
        y=np.sqrt(np.maximum(0.,norm(aa)**2-ahead**2))
        axis=unit(d);pole=t@aa;pole=unit(pole-dot(pole,axis)[:,None]*axis)
        k=axis*ahead[:,None]+pole*y[:,None]
        x=orient(unit(t@aa),unit(k))@t
        z=orient(unit(s@bb),unit(d-k))@s
        setq(a,tr(parent)@x);setq(b,tr(x)@z);setq(c,tr(z)@f)
def output(tag):
    g,p,q,loc,w=geometry(tag)
    frozen=cast.feet(tag)
    src=dict(np.load(FOOT/(tag+'.npz')))
    with np.load(FOOT/'finale'/'motion.npz') as z:
        k=slice(round(366.2*FPS),round(374.5*FPS)+1)
        src['ankle_world_cm'][k]=z[tag+'_ankle']
        src['foot_pitch_deg'][k,1 if tag=='Y' else 0]=z[tag+'_pitch']
    wt=affected(tag,p.steps)
    included=(wt==1);between=(wt>0)&(wt<1)
    dW=abs(frozen['world']-w).max(axis=(1,2))
    dF=abs(src['ankle_world_cm']-p.feet).max(axis=(1,2))
    cut=(dW>.001)|(dF>.001)
    notfull=cut&between
    if notfull.any():print('cut WARNING',tag,T[notfull].min(),T[notfull].max(),int(notfull.sum()))
    # Old and new motions must switch together even where a previous contact was delayed.
    wt[notfull]=1.
    included=wt==1;between=(wt>0)&(wt<1)
    combined={k:frozen[k].copy() for k in ('q','loc','world')}
    for k,v in [('q',q),('loc',loc),('world',w)]:
        combined[k][included]=v[included]
        if k=='world':continue
        idx=(slice(None),)+(None,)*(v.ndim-1)
        blended=combined[k]+wt[idx]*(v-combined[k])
        if k=='q':blended=blended/norm(blended)[...,None]
        combined[k][between]=blended[between]
    for k,v in [('ankle_world_cm',p.feet),('foot_pitch_deg',p.pitch),('foot_yaw_deg',p.theta),('yaw_deg',p.pose[:,2])]:
        combined[k]=src[k].copy()
        combined[k][included]=v[included]
    anchor_blend(tag,combined,between)
    combined.update(fps=np.array(60),bone_names=src['bone_names'])
    for key in ['q','loc','world']:assert np.array_equal(combined[key][21972:22471],frozen[key][21972:22471])
    return combined,p,wt
def run():
    log(f'PID {os.getpid()} python body.py，CPU 2，独立试验版。')
    trial=HERE/'trial';trial.mkdir(exist_ok=True)
    for tag in 'YR':
        m,p,wt=output(tag)
        np.savez_compressed(trial/(tag+'.npz'),**m)
        contacts=[]
        for ev in p.steps:
            mask=(T>=ev.start)&(T<ev.finish)
            print(tag,ev.title,'z',m['loc'][mask,2].min().round(2),'x',abs(m['loc'][mask,0]).max().round(2))
            for e in ev.points:
                contacts.append(dict(group=ev.title,side='LR'[e.j],launch=float(e.launch),land=float(e.land),cm=round(e.length,3),arc=round(e.lift,3),ankle0=e.P.tolist(),ankle1=e.Q.tolist()))
        (trial/(tag+'.json')).write_text(json.dumps(contacts,indent=1))
        log(f'{tag} 共 {len(contacts)} 次落脚，trial/{tag}.npz，含 last 区间逐位一致。下一步全程足底、接缝与鞋/裙/腿实物检查。')
if __name__=='__main__':run()
