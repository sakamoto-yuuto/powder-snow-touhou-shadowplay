"""Solve the lower body in stage coordinates, then emit local quaternion basis."""
from rhythm import *
from scipy.ndimage import gaussian_filter1d
def music(tag,p):
    with np.load(ROOT.parent/'music'/'curves.npz') as a:
        breath=smooth(a['swell'].astype(float),13.)
        lead=smooth(a['vocal_'+tag].astype(float),16.)
    lines=json.loads((ROOT.parent/'music'/'score.json').read_text())['lines']
    active=ramp(T,ROUTE[tag][0][0],ROUTE[tag][0][0]+.55)
    locs=([(-1.,0.),(192.5,0.),(197.3,1.5),(200.3,2.3),(204.,-.9),(210.,-1.9),(216.,1.7),(221.,.65),
        (225.,-2.05),(231.,-1.40),(235.,1.95),(240.,2.35),(244.,-.6),(248.,1.3),(251.,.5)] if tag=='R'
        else [(-1.,0.),(251.,0.)])
    times=np.array([254.8,258.95,262.1,266.3,270.2,274.,278.,281.4,285.3,289.,293.,296.7,301.5,305.5,310.6,314.3,319.8,323.,327.8,332.,336.9,339.8,
        343.1,345.9,350.7,354.3,358.4,362.6,367.3,371.0,375.,378.,382.9,385.,389.,392.6,396.,401.3,407.6,412.3,418.4,422.7,426.3,432.,436.2,441.2,444.3,446.55,449.6,451.2])
    y=[-.55,1.4,2.,-.3,-2,-1.2,.8,1.67,-1.6,-2.1,1.7,.1,1.45,2.,-1.1,-1.7,.2,1.1,.1,.85,-1.,-.8,
        1.55,.7,-1.9,-2.2,1.65,.43,1.7,-.4,-1.8,-1.,1.,1.5,.4,-.7,-1.15,.2,.7,.2,-.65,-.8,.51,1.,.45,-.4,-.9,-.3,.2,.25]
    r=[1.9,1.1,-.7,-2.2,1.,1.92,-1.5,-2.12,-1.06,1.55,.55,-.24,-1.47,.24,2.,.94,-1.9,-.84,.3,-1.2,.8,1.5,
        -1.38,-1.72,1.54,.67,-1.8,.44,-1.08,-1.52,1.6,1.17,-1.,-.9,1.05,1.4,.63,-.61,-.2,.55,.37,-.81,-.25,.29,.81,1.,.45,-.2,-.5,-.4]
    offset=0 if tag=='Y' else .24
    drift=key(T,locs+list(zip(times+offset,y if tag=='Y' else r)))
    inhale=np.zeros(N)
    for line in lines:
        if line['singer'] in (tag,'B'):
            x=line['voice_start'];w=line['voice_end']
            inhale+=np.exp(-((T-x+.24)/.35)**2)*.75-.48*np.exp(-((T-w)/.41)**2)
    standing=1.-p.walking
    ending=ramp(T,390.,395.)
    dyn=breath*(1.-.8*ending)
    beat=(T-73.87)*np.pi*2*86/60.+(.12 if tag=='Y' else .53)
    pulse=(np.sin(beat*.25)+.21*np.sin(beat*.5+1.1))*(.12+.36*dyn)
    vocal=(.1+.9*lead)
    arc=inhale*.65+np.sin(beat*.154+offset)*(.17+.17*dyn)
    transX=standing*(drift+pulse)+p.phrasing[:,0]
    transY=standing*(-.5*lead-.26*arc-.12*np.cos(beat*.32))-.25*p.walking+p.phrasing[:,1]
    # Load the support hip and allow a controlled lower bend at the turns.
    transZ=standing*(-.62+.15*arc+.1*dyn*np.sin(beat-.75)-.19*lead)
    transZ+=p.walking*(-1.20-.45*p.spin)+p.phrasing[:,2]
    transZ-=.42*(np.exp(-((T-(378.7+offset*2.))/ .35)**2)+np.exp(-((T-(382.3+offset*2.))/ .38)**2))
    voicePitch=standing*(-.25+.7*arc+.68*lead)+p.walking*1.9
    tilt=-.53*transX+.27*p.phrasing[:,4]
    vel=smooth(np.gradient(p.pose[:,2])*60.,3.)
    yawHip=standing*(-.47*drift+.46*pulse)+p.phrasing[:,3]+vel*.014
    pelvis=rz(active*yawHip)@ry(active*tilt)@rx(active*voicePitch)
    waist=rz(active*(-.31*yawHip+.35*drift))@ry(active*(.19*tilt+.16*arc))@rx(active*(.24*voicePitch-.72*arc-.34*lead))
    root=active[:,None]*np.column_stack([transX,transY,transZ])
    return pelvis,waist,root,active
def costume(g,p,m,loc,active):
    # Acceleration is evaluated in the changing local basis. Both chains mostly
    # follow the pelvis, with a fraction of a beat of drag on the hem.
    az=p.pose[:,2]
    spin=smooth(np.gradient(az)*60.,5.)
    accel=smooth(np.gradient(spin)*60.,6.)
    x=p.pose[:,:2]+mv(rz(az),loc)[:,:2]
    v=smooth(np.gradient(x,axis=0)*60,5.)
    dv=smooth(np.gradient(v,axis=0)*60,6.)
    local=mv(rz(-az),np.column_stack([dv,np.zeros(N)]))
    wave=np.sin((T-73.87)*np.pi*86/60.)*p.walking
    roll=np.clip(local[:,0]*.009+spin*.004,-2.1,2.1)
    pitch=np.clip(local[:,1]*-.010+.6*wave,-1.8,1.8)
    twist=np.clip(-.042*spin-.006*accel,-10,10)
    tilt=Rot.from_matrix(m['pelvis']).as_euler('xyz',degrees=True)
    for i,b in enumerate(('skirt.01','skirt.02')):
        t=.7 if i==0 else 1.
        lag=4 if i==0 else 8
        mat=rz(active*t*np.roll(twist,lag))@ry(active*t*(np.roll(roll,lag)-.20*tilt[:,1]))@rx(active*t*(np.roll(pitch,lag)-.29*tilt[:,0]))
        m[b]=m[g.parent[b]]@mat
def solve(tag):
    g=rig(tag);p=plan(tag);pelvis,waist,loc,active=music(tag,p)
    m=dict(root=I,pelvis=pelvis,spine=waist)
    W=rz(p.pose[:,2]);minimum=np.full(N,100.)
    limbs=[]
    for j,s in enumerate(('.L','.R')):
        tu='thigh'+s;sh='shin'+s;ft='foot'+s
        foot=mv(tr(W),p.feet[:,j]-np.column_stack([p.pose[:,:2],np.zeros(N)]))
        hip=g.h['pelvis']+pelvis@(g.h[tu]-g.h['pelvis'])
        rel=foot-hip
        aa=norm(g.d[tu]);bb=norm(g.d[sh])
        d=aa+bb-(.038+.096*active)
        extent=np.sqrt(np.maximum(0,d*d-norm(rel[:,:2]-loc[:,:2])**2))
        minimum=np.minimum(minimum,extent+rel[:,2])
        limbs.append((tu,sh,ft,foot,hip,aa,bb))
    offset=np.maximum(0.,loc[:,2]-minimum)
    # Avoid knee snaps by spreading tiny deficits over neighbours, not by allowing
    # an active toe to leave the ground. The initial still is exactly at rest.
    correction=np.maximum(offset,smooth(maximum_filter1d(offset,5),3.35))
    loc[:,2]-=correction*active
    loc[:,2]=np.minimum(loc[:,2],minimum)
    for j,(tu,sh,ft,foot,hip,aa,bb) in enumerate(limbs):
        delta=foot-hip-loc;D=norm(delta)
        assert D.max()<aa+bb-.001
        axis=unit(delta)
        reach=(aa*aa-bb*bb+D*D)/(2*D)
        y=np.sqrt(np.maximum(0,aa*aa-reach*reach))
        rest=g.d[tu]+g.d[sh];rest=unit(rest)
        pole0=unit(g.d[tu]-dot(g.d[tu],rest)*rest)
        footYaw=p.theta[:,j]-p.pose[:,2]
        swivel=footYaw*.60+yaw(pelvis)*.4
        base=rz(swivel)
        pole1=base@unit(np.array([-.08*(1-2*j),-1.,0.]))
        front=mix(pole0,pole1,active)
        pole=unit(front-dot(front,axis)[:,None]*axis)
        knee=reach[:,None]*axis+y[:,None]*pole
        m[tu]=orient(base@unit(g.d[tu]),unit(knee))@base
        m[sh]=orient(base@unit(g.d[sh]),unit(delta-knee))@base
        m[ft]=rz(footYaw)@rx(p.pitch[:,j])
    costume(g,p,m,loc,active)
    # Upper body and appendages are reserved for the director.
    q=np.zeros((N,58,4),np.float32);q[:,:,0]=1.
    for i in (1,2,10,11,12,17,18,19,24,25):
        b=g.names[i]
        rel=g.R[b].T@tr(m[g.parent[b]])@m[b]@g.R[b]
        qs=Rot.from_matrix(rel).as_quat(scalar_first=True)
        qs[1:]*=np.cumprod(np.where(dot(qs[:-1],qs[1:])<0,-1.,1.))[:,None]
        q[:,i]=qs
    q[active==0]=0.;q[active==0,:,0]=1.;loc[active==0]=0.
    world=np.repeat(np.eye(4)[None,:,:],N,axis=0)
    world[:,:3,:3]=W
    world[:,:2,3]=p.pose[:,:2]
    return g,p,q,loc.astype('f4'),world.astype('f4')
def deliver(tag):
    g,p,q,loc,world=solve(tag)
    out=ROOT/'trial'
    out.mkdir(exist_ok=True)
    dest=out/(tag+'.npz')
    np.savez_compressed(dest,q=q,loc=loc,world=world,bone_names=np.array(g.names),fps=np.array(FPS),
        ankle_world_cm=p.feet.astype('f4'),yaw_deg=p.pose[:,2].astype('f4'),foot_yaw_deg=p.theta.astype('f4'),foot_pitch_deg=p.pitch.astype('f4'))
    (out/(tag+'_steps.json')).write_text(json.dumps(p.steps,ensure_ascii=False,indent=2),encoding='utf8')
    omega=2*np.degrees(np.arccos(np.clip(dot(q[:-1].astype(float),q[1:].astype(float)),-1,1)))*60
    print(tag,'loc',np.percentile(loc,[0,25,75,100],axis=0).round(2))
    print(tag,'omega',[(g.names[i],int(omega[:,i].max()),round(T[omega[:,i].argmax()],3)) for i in [1,2,10,11,12,17,18,19,24]])
    note(f'{dest.name} 临时解 {len(q)} 帧，局部根范围 {np.ptp(loc.astype(float),axis=0).round(2).tolist()} cm，最大角速 {omega.max():.1f}°/s，下一步接地与交叠检查。')
if __name__=='__main__':
    note(f'PID {os.getpid()} python dance.py > dance.log，全片 60 Hz 约束求解，无场景写入。')
    for tag in sys.argv[1:] or 'YR':deliver(tag)
