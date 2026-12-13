"""Ground-contact correction for the two court-shoe profiles. Distances are centimetres."""
from transfer import *
from scipy.ndimage import minimum_filter1d,maximum_filter1d

def sole(g,s):
    # Measured heel tips / metatarsal pad / raised toe of V18. Offsets from ankle.
    y=g.tag=='Y'
    heel,ball,tip=(2.26,-9.36,-13.69) if y else (3.96,-6.84,-10.64)
    h=g.h['foot'+s]
    r=1.03 if y else .69
    a=[[0,heel-r,0],[0,heel+r,0],[r,heel,0],[-r,heel,0],[0,heel,0],
       [0,ball,0],[0,ball+2,.03],[0,ball-1.2,0],[0,tip+.75,.065],[0,tip,.49]]
    for sg in [-1,1]:
        a.extend([[sg*2.6,ball,.10],[sg*3.27,ball+1,.39],[sg*1.6,tip+1.1,.17],
                  [sg*2.7,ball-1,.21],[sg*2,ball+2.2,.14],[sg*2.9,0,3.2],[sg*2.4,heel+2,3.7]])
    return np.array(a)-np.array([0,h[1],h[2]])
def groundpoints(g,m,loc=0):
    h=fk(g,m)
    points=np.stack([h['foot'+s][:,None,:]+sole(g,s)@tr(m['foot'+s]) for s in ('.L','.R')],1)
    if np.ndim(loc)>0:points+=np.asarray(loc)[:,None,None,:]
    return points

def ankle_motion(g,a,m,s):
    k='foot'+s
    ori=a.r[k];ank=a.ankle[s]
    # Level the shoe under load; retain the toe action during a step, balance or leap.
    floor=np.percentile(ank[:,2],8)
    low=min(floor,12.25 if a.bvh else 8.2)
    if a.code.startswith('05'):low=min(floor,7.4)
    w=ramp(ank[:,2]-low,3.7,.5)
    v=smooth(norm(np.gradient(ank,axis=0))*RATE,1.)
    still=w*ramp(v,67,16)
    baseline=np.degrees(np.arcsin(np.clip(ori[:,2,1],-1,1)))
    # Actual calibration frames may cover the full clip or be absent for a lifted foot.
    idx=(still>.26)
    if idx.sum()<5:idx=w>.65
    ref=np.clip(np.median(baseline[idx]),-17,13) if np.any(idx) else 0.
    foot=ori@rx(-ref)
    forward=-foot[:,:,1]
    pitch=np.degrees(-np.arcsin(np.clip(forward[:,2],-1,1)))
    roll=-np.degrees(np.arctan2(foot[:,2,0],foot[:,2,2]+1e-8))
    roll=np.clip(roll,-23,23)*(1-w)*.57
    # The early mocap toe joints are noisy. Replace excessive excursions by the measured
    # altitude of the ankle over the metatarsal pad when the toe remains close to ground.

    sh=m['shin'+s]@tr(orient(g.d['shin'+s],-Z))
    # Relative swing and twist keep the lifted ankle continuous past vertical.
    relative=tr(sh)@foot
    v=Rot.from_matrix(relative).as_rotvec()*180/np.pi
    good=(norm(v)<101)
    if np.count_nonzero(good)>4:
        for dim in range(3):v[:,dim]=np.interp(a.t,a.t[good],v[good,dim])
    v[:,0]=np.clip(v[:,0],-46,66)
    v[:,1]=np.clip(v[:,1],-14,14)
    v[:,2]=np.clip(v[:,2],-39,39)
    free=sh@Rot.from_rotvec(np.deg2rad(smooth(v,2.7))).as_matrix()
    # Low-pass the azimuth of the shoe axis in ground coordinates.
    side=unit(np.cross(Z,forward))
    aturn=smooth(yaw(foot),1.85 if a.fast else 3.6)
    pitch=np.clip(pitch,-27,71)
    dp=ank[:,2]-low
    expected=np.degrees(np.arcsin(np.clip(dp/13.0,0,.93)))
    blend=ramp(dp,1.0,8.0)*ramp(pitch,15,42)*ramp(dp,22,11)
    pitch=(1-blend*.62)*pitch+blend*.62*expected
    pitch=smooth(pitch*(1-still*.995)*(1-w*.23),1.6)
    roll=smooth(roll,2.)
    tilt=rz(aturn)@rx(pitch)@ry(roll)
    angle=np.degrees(Rot.from_matrix(tr(sh)@tilt).magnitude())
    load=ramp(dp,19,5)*ramp(angle,91,55)
    load=smooth(load,1.6)*ramp(angle,112,79)
    m[k]=matclean(blendrot(free,tilt,load),1.35)

def lower(g,a,m):
    for s in ['.L','.R']:
        f=a.r['thigh'+s];shin=a.r['shin'+s]
        rel=tr(m['pelvis'])@f
        swing=orient(Z,rel[:,:,2])
        raw=(yaw(tr(swing)@rel)+180)%360-180
        keep=np.abs(raw)<81
        if not keep.all() and keep.any():
            raw=np.interp(a.t,a.t[keep],raw[keep])
        twist=smooth(raw,1.6)
        thigh=m['pelvis']@swing@rz(twist)
        m['thigh'+s]=thigh@orient(g.d['thigh'+s],-Z)
        if a.bvh:
            full=shin
        else:
            angle=Rot.from_matrix(tr(f)@shin).as_euler('xyz',degrees=True)[:,0]
            angle=np.maximum(3,smooth(angle,1))
            if a.code.startswith('05'):
                angle=np.maximum(4,angle-6*ramp(angle,70,18))
            full=thigh@rx(angle)
        m['shin'+s]=full@orient(g.d['shin'+s],-Z)
        ankle_motion(g,a,m,s)

def steps(points):
    z=points[:,:,:,2]
    floor=np.min(z,axis=2)
    zone=np.exp(-(z-floor[:,:,None])/.25)
    zone/=zone.sum(axis=2,keepdims=True)
    weights=.5*(zone[1:]+zone[:-1])
    # Velocity of the material points in contact, ignoring the changing pressure center.
    d=(np.diff(points,axis=0)*weights[:,:,:,None]).sum(2)
    return d,floor,zone

def estimate(g,a,m):
    grounded=groundpoints(g,m)
    hip=(a.hip-a.hip[0])*((norm(g.d['thigh.L'])+norm(g.d['shin.L']))/a.leg)
    pts=grounded+hip[:,None,None,:]
    d,fl,zone=steps(pts)
    # A narrower stance and a higher heel can lower the swing foot below its
    # support mate. Elevate it using its measured tangential speed as evidence.
    v=norm(d[:,:,:2])*RATE
    vel=smooth(np.vstack([v[:1],v]),1.5)
    H=fl-fl.min(axis=1,keepdims=True)
    bias=ramp(vel,24,147)*5.
    gap=np.maximum(0,bias-H)
    gap=smooth(gap,1.1)
    # Correct the moving leg locally; avoid raising body weight over an airborne toe.
    for i,s in enumerate(['.L','.R']):
        goal=fk(g,m)['foot'+s]+gap[:,i,None]*Z
        ik(g,m,s,np.zeros_like(hip),goal,np.ones(len(hip)))
    grounded=groundpoints(g,m)
    pts=grounded+hip[:,None,None,:]
    d,fl,zone=steps(pts)
    bottom=fl.min(axis=1)
    # During jumps, preserve the original flight curve. No inferred ballistic motion.
    vz=bottom-np.percentile(bottom,25)
    if a.name in ('arabesque','jete','pursue','leap','halt','orbit_a','orbit_b','jog','jogstop'):
        air=ramp(vz,2.,6.)*np.maximum(0,vz-1.8)
        air=smooth(air,.85)
    else:air=0*vz
    # Compensate only the horizontal velocity of the contact patch, preserving travel.
    h=fl-bottom[:,None]
    w=np.exp(-.5*(h[:-1]+h[1:])/.48)
    vx=norm(d[:,:,:2])*RATE
    w*=.03+np.exp(-.5*(vx/34)**2)
    w/=w.sum(1,keepdims=True)
    conf=ramp(np.minimum(air[1:],air[:-1]),3.5,.18)
    conf*=ramp(np.sum(vx*w,axis=1),185,64)
    dx=np.sum(d[:,:,:2]*w[:,:,None],axis=1)*conf[:,None]
    root=hip.copy()
    root[1:,:2]-=np.cumsum(dx,axis=0)
    root[:,2]+=air-bottom
    return root

def runs(v):
    spans=np.flatnonzero(np.diff(np.r_[0,np.asarray(v,'i4'),0])).reshape(-1,2)
    return [(int(l),int(r)) for l,r in spans if r-l>=6]
def ik(g,m,s,root,goal,weight):
    thigh='thigh'+s;shin='shin'+s;foot='foot'+s
    h=fk(g,m)
    hip=h[thigh]+root;knee=h[shin]+root;ankle=h[foot]+root
    desired=mix(ankle,goal,weight)
    delta=desired-hip
    axis=unit(delta)
    aa=norm(g.d[thigh]);bb=norm(g.d[shin])
    d=norm(delta).clip(abs(aa-bb)+1e-4,aa+bb-.001)
    x=(aa*aa-bb*bb+d*d)/(2*d);y=np.sqrt(np.maximum(0,aa*aa-x*x))
    # Reuse the captured bend plane, including knee direction under a turnout.
    old=unit(ankle-hip)
    pole=knee-hip-dot(knee-hip,old)[:,None]*old
    # Near full extension use the captured thigh twist instead of an unstable pole.
    front=m[thigh]@(-Y)
    pole=mix(front,unit(pole),ramp(norm(pole),.22,1.4))
    pole=unit(pole-dot(pole,axis)[:,None]*axis)
    new=x[:,None]*axis+y[:,None]*pole
    for b,fr,to in [(thigh,knee-hip,new),(shin,ankle-knee,d[:,None]*axis-new)]:
        m[b]=orient(fr,to)@m[b]
def anchor(g,a,m,loc):
    """Remove small residual drift of the unloaded foot during double support."""
    pts=groundpoints(g,m,loc)
    h=fk(g,m);N=len(loc);index=np.arange(N)
    target={};weight={};minimum=loc[:,2].copy()
    for j,s in enumerate(('.L','.R')):
        foot='foot'+s
        pos=h[foot]+loc
        sole_z=pts[:,j,:,2].min(1)
        flatness=1-m[foot][:,2,2]
        av=smooth(norm(np.gradient(pos,axis=0))*RATE,1)
        turn=smooth(np.abs(np.gradient(yaw(m[foot])))*RATE,1.)
        mask=(sole_z<1.05)&(flatness<.007)&(av<39.)&(turn<78.)
        mask=minimum_filter1d(maximum_filter1d(mask,3),3)
        wt=np.zeros(N)
        goal=pos.copy()
        for l,r in runs(mask):
            span=slice(l,r)
            if np.ptp(pos[span],axis=0).max()>10:continue
            side=m[foot][span,:,0].mean(axis=0)
            held=rz(np.degrees(np.arctan2(side[1],side[0])))
            lock=np.median(pos[span],axis=0)
            lock[2]=g.h[foot][2]
            fade=ramp(index,l-5,l)*ramp(index,r+4,r-1)
            sel=(fade>wt)
            m[foot][sel]=blendrot(m[foot][sel],held,fade[sel])
            goal[sel]=lock
            wt[sel]=fade[sel]
        target[s]=goal;weight[s]=wt
        delta=mix(pos,goal,wt)-h['thigh'+s]-loc
        # If a slight change in leg proportions leaves the straight leg just short,
        # lower the hip by the minimum amount needed to keep the planted foot still.
        d=norm(g.d['thigh'+s])+norm(g.d['shin'+s])-.018
        zg=np.sqrt(np.maximum(0,d*d-norm(delta[:,:2])**2))
        minimum=np.minimum(minimum,loc[:,2]+np.maximum(-1.9,np.minimum(0,zg+delta[:,2]))*wt)
    loc[:,2]-=smooth(maximum_filter1d(loc[:,2]-minimum,3),1.1)
    for s in ['.L','.R']:ik(g,m,s,loc,target[s],weight[s])
    pts=groundpoints(g,m,loc)
    dz=pts[...,2].min(axis=(1,2))
    loc[:,2]-=np.minimum(0,dz)
    return loc

def minimize_slip(dx,weight,stiffness=18):
    # y is a correction to the ankle in world space. Penalize large or jittery
    # offsets, with a strong no-slip constraint while the shoe is loaded.
    from scipy.sparse import diags
    from scipy.sparse.linalg import spsolve
    n=len(dx)+1
    d1=diags([-1,1],[0,1],shape=(n-1,n),dtype=float)
    d2=diags([1,-2,1],[0,1,2],shape=(n-2,n),dtype=float)
    w=diags(weight*1100)
    system=diags([np.ones(n)],[0])+stiffness*d2.T@d2+d1.T@w@d1
    offset=spsolve(system.tocsc(),-d1.T@w@dx)
    return offset
def clean_ground(g,a,m,loc):
    h=fk(g,m)
    pts=groundpoints(g,m,loc)
    d,f,_=steps(pts)
    old=loc.copy()
    loc=smooth(loc,1.45 if a.fast else 1.95)
    if a.name=='pickup':
        # Match the captured right-hand low point after accounting for shorter arms.
        end=g.tails[g.names.index('middle.03.R')]-g.h['hand.R']
        fingertip=h['hand.R']+loc+m['hand.R']@end
        low=np.min(fingertip[:,2])
        loc[:,2]-=np.clip(low-1.8,0,12)*ramp(fingertip[:,2]-low,39,0)
    # For the half-kneel the right toe also supports the bent knee. Correct the
    # rear ankle for the lower sole of the shoe and seat the knee above the floor.
    kneeling=np.zeros(len(loc))
    if a.name=='kneel':
        knee0=h['shin.R'][:,2]+old[:,2]
        kneeling=ramp(knee0,23.,12.)
        loc[:,2]-=smooth(kneeling*np.minimum(8.,np.maximum(0,knee0-4.25)),1.2)
    target={};short=np.zeros(len(loc))
    for j,s in enumerate(('.L','.R')):
        remaining=f[:,j]*(1.-kneeling) if s=='.R' else f[:,j]
        active=ramp(np.maximum(remaining[:-1],remaining[1:]),1.15,.12)
        offset=minimize_slip(d[:,j,:2],active,125 if a.name=='pivot_a' else 18)
        target[s]=h['foot'+s]+old
        target[s][:,:2]+=offset
        if s=='.R' and a.name=='kneel':
            target[s][:,2]-=f[:,j]*kneeling
        # Keep the airborne limb close to its captured arc just before impact.
        speed=smooth(norm(np.gradient(target[s],axis=0))*RATE,1.25)
        pre=ramp(f[:,j],.16,2.)*ramp(speed,110.,360.) if a.name=='pivot_a' else 0.
        filtered=smooth(target[s],2.15)
        target[s][:,:2]=mix(target[s][:,:2],filtered[:,:2],pre)
        if a.name.startswith('medal_') and s=='.R':
            from release import support_right
            support_right(g,a,m,target[s],f[:,j].copy())
        rel=target[s]-h['thigh'+s]-loc
        leg=norm(g.d['thigh'+s])+norm(g.d['shin'+s])-.08
        extent=np.sqrt(np.maximum(0,leg*leg-norm(rel[:,:2])**2))
        short=np.maximum(short,np.maximum(0,-rel[:,2]-extent))
    loc[:,2]-=smooth(maximum_filter1d(np.minimum(4.0,short),7),1.6)
    for s in ('.L','.R'):ik(g,m,s,loc,target[s],np.ones(len(loc)))
    if a.name=='kneel':
        # Preserve the captured contact interval while fitting the final knee height.
        for repeat in range(2):
            current=fk(g,m)['shin.R'][:,2]+loc[:,2]
            loc[:,2]-=smooth(np.clip(current-4.25,-2,2)*kneeling,1.6)
            for s in ('.L','.R'):ik(g,m,s,loc,target[s],np.ones(len(loc)))
    lowest=groundpoints(g,m,loc)[...,2].min((1,2))
    loc[:,2]-=np.minimum(0,lowest)
    return loc

def solve(g,a):
    m=upper(g,a)
    if a.name.startswith('medal_'):
        from release import shape
        m=shape(g,a,m)
    lower(g,a,m)
    root=estimate(g,a,m)
    root=anchor(g,a,m,root)
    root=clean_ground(g,a,m,root)
    # Remove tiny residual drift introduced by the second leg in double support.
    d,f,_=steps(groundpoints(g,m,root))
    z=.5*(f[1:]+f[:-1]);v=norm(d[:,:,:2])*RATE
    weight=np.exp(-z/.32)/(1+(v/35.)**4)
    weight/=np.maximum(1e-8,weight.sum(axis=1,keepdims=True))
    trust=ramp(z.min(axis=1),.7,.12)*ramp((weight*v).sum(1),137,57)
    root[1:,:2]-=np.cumsum((weight[:,:,None]*d[:,:,:2]).sum(1)*trust[:,None],axis=0)
    root[:,:2]-=root[:1,:2]
    return m,root
