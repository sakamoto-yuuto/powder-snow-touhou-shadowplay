"""Pressure, heel roll, individual closing steps, and stage-space arcs."""
from sequence import *
@lru_cache(None)
def measures(tag):
    from build import decode
    from rhythm import section
    g=rig(tag)
    ref={}
    for file in ('walk','arrive','about'):
        with np.load(FILM/'performance'/'clips'/(file+'.npz')) as d:
            h,m=decode(g,d[tag].astype(float),d[tag+'_loc'].astype(float));z=d[tag+'_sole_cm']
        for j,k in enumerate(names):
            xs=[]
            for a,b in section(z[:,j]>.4):
                if a<4 or b>=len(z)-5 or b-a<20:continue
                disp=h[k][a:b]-h[k][a];L=norm(disp[-1])
                if file=='walk' and L<80:continue
                if file=='arrive' and L>=60:continue
                if file=='about' and not 35<L<80:continue
                progress=np.maximum.accumulate(np.clip(disp@disp[-1]/L**2,0.,1.))
                angle=np.rad2deg(np.arcsin(np.clip(m[k][a:b,2,1],-1.,1.)))
                arc=z[a:b,j]/np.max(z[a:b,j])
                h0=h['pelvis'][a:b,2]
                hh=h0-np.linspace(h0[0],h0[-1],b-a)
                xs.append(PchipInterpolator(np.linspace(0,1,b-a),np.column_stack((progress,angle,arc,hh)))(np.linspace(0,1,101)))
            if xs:ref[file,j]=PchipInterpolator(np.linspace(0,1,101),gf(np.median(xs,axis=0),1.1,axis=0))
    return ref
def gaitcurve(tag,ev,e,x):
    mode=ev.mode;db=measures(tag)
    key='arrive' if e.close and mode=='walk' else 'about' if mode in ('spin','pivot') else 'walk'
    return db.get((key,e.j),db.get((key,0),db['walk',e.j]))(x)
def flight(tag,ev,e,p,ix):
    j=e.j;length=e.length;sg=e.s;start=e.launch;end=e.land;D=end-start
    turn=ev.mode in ('spin','pivot')
    drive=ev.mode=='walk'
    force=np.clip((length-8.)/90.,0.,1.)
    stride=np.clip((length-4)/40.,0.,1.)
    angle=abs(e.B-e.A)
    # The travelling foot has already rolled forward during late support.
    pre=(.157+.088*force) if drive else .109 if turn else .121
    finish=.11 if ev.mode=='spin' else .148
    aa=np.searchsorted(T,start-pre-.016);bb=np.searchsorted(T,end+finish+.016)
    tt=T[aa:bb]
    f=np.clip((tt-start)/D,0,1)
    raw=gaitcurve(tag,ev,e,f)
    pad=.090 if drive else .125 if ev.mode=='spin' else .145
    vv=np.clip((f-pad)/(1.-2.*pad),0,1)
    v0=gaitcurve(tag,ev,e,vv)[:,0]
    smoothing=ramp(vv,0,.2)*(1.-ramp(vv,.80,1.))
    # Measured ankle timing is straighter than the path of a full, stationary-foot ease.
    v=(vv*vv*(3.-2.*vv))+(v0-vv*vv*(3.-2.*vv))*smoothing*(.82 if drive else .36)
    direct=e.P+(e.Q-e.P)*v[:,None]
    tangent=sg*rz(e.A+v*(e.B-e.A))[:,:,0][:,:2]
    if ev.mode=='spin':
        u0=ev.points[e.i-2].u if e.i>=2 else 0.
        u=u0+v*(e.u-u0)
        track=path(ev,u)
        ta=path(ev,u0);tb=path(ev,e.u)
        a=R(-ta[2])@(e.P-ta[:2]);b=R(-tb[2])@(e.Q-tb[:2])
        off=a+v[:,None]*(b-a)
        orbit=track[:,:2]+mv(rz(track[:,2])[:,:2,:2],off)
        direct=.90*orbit+.10*direct
    elif ev.mode=='pivot':
        direct+=tangent*(np.sin(np.pi*v)**2*1.48)[:,None]
    elif ev.mode=='side':
        direct+=((R(.5*(e.A+e.B))@np.array([0.,-1.]))*(np.sin(np.pi*v)**2*(1.63 if not e.close else 1.05))[:,None])
    else:
        # A small circumduction opens the moving foot clear of the supporting ankle.
        direct+=tangent*(np.sin(np.pi*v)**2*(.48+1.31*stride))[:,None]
    sweep=.55*vv**2*(3-2*vv)+.45*smoothstep(vv)
    if turn:
        # Spread hip and ankle turn over the whole clear phase. The load remains motionless.
        x=np.minimum(vv,1.-vv)
        a=.265
        m=np.where(x<a,(x/2.-a/(2.*np.pi)*np.sin(np.pi*x/a)),x-a/2.)/(1.-a)
        sweep=np.where(vv<.5,m,1.-m)
    toe=e.A+(e.B-e.A)*sweep
    # Heel lead into contact, then forefoot pressure, never rotate a flat, loaded sole.
    preload=(5.1*stride+14.55*force) if drive else (1.4*stride+min(angle/50.,1.)*2.05)
    if e.i==0:preload*=.53
    peak=(9.3*stride+20.6*force+1.89) if drive else 2.2+4.1*stride+min(angle/60.,1.)*1.8
    if e.i==0 and drive:peak*=.74
    lower=(3.25*stride+4.7*force) if drive and not e.close else 1.18*stride
    keys=[start-pre,start,start+.225*D,start+.425*D,start+.623*D,start+.823*D,end,end+finish]
    anglecurve=timed(tt,keys,[0.,preload,peak,.77*peak,.075*peak,-1.25*lower,-lower,0.],.82)
    mk=hold(f,.04,.20,.69,.96)
    measured=raw[:,1]*peak/48.
    pitch=anglecurve+(measured-anglecurve)*mk*(.26 if drive else .059)
    pitch*=hold(tt,start-pre,start-pre+.05,end+finish-.05,end+finish)
    roll=rolly(tag,j,pitch)
    if drive:
        lift=1.08+1.55*stride+1.57*force
        if e.close:lift*=.80
    elif ev.mode=='pivot':lift=.67+stride*1.05+min(angle/100.,1.)*.46
    elif ev.mode=='spin':lift=1.30+stride*1.46
    else:lift=.74+1.68*stride
    phase=np.clip(f+.05*np.sin(np.pi*f),0,1)
    z0=np.sin(np.pi*phase)**1.42
    arc=lift*(z0+(.37 if drive else .19)*(raw[:,2]-z0)*hold(f,.0,.15,.79,1.))
    arc=gf(arc,.8)
    r=shoes(tag)[j]['profile']
    target=-(r@tr(rx(pitch)))[...,2].min(axis=1)
    # Arc includes toe clearance above the floor, even with a heeled, pitched shoe.
    p.feet[aa:bb,j,:2]=direct+(rz(toe)[:,:,1][:,:2])*roll[:,None]
    p.feet[aa:bb,j,2]=target+arc
    p.feet[bb:,j,:2]=e.Q;p.feet[bb:,j,2]=e.flat
    p.theta[aa:bb,j]=toe;p.theta[bb:,j]=e.B
    p.pitch[aa:bb,j]=pitch
    e.lift=float(max(arc));e.peak=float(peak);e.moved=length
def choreograph(tag):
    g=rig(tag);init=np.array(st.START[tag],float)
    tracks=sequence(tag);pose=np.repeat(init[None,:],N,axis=0)
    feet=np.zeros((N,2,3));theta=np.full((N,2),init[2]);pitch=np.zeros((N,2))
    for j,k in enumerate(names):
        feet[:,j]=rz(init[2])@g.h[k]+np.r_[init[:2],0.]
    p=SimpleNamespace(pose=pose,feet=feet,theta=theta,pitch=pitch,steps=tracks,
        ph=np.zeros((N,9)),walking=np.zeros(N),spin=np.zeros(N),phrasing=np.zeros((N,7)))
    for ev in tracks:
        ii=np.searchsorted(T,ev.start);jj=np.searchsorted(T,ev.finish)
        ix=slice(ii,jj);tt=T[ix]
        first=ev.points[0];last=ev.points[-1]
        for e in ev.points:flight(tag,ev,e,p,ix)
        ct=[ev.start,first.launch-.16];cx=[0,0]
        support=[ev.start];mx=[0.]
        twist=[ev.start];my=[0.]
        roll=[ev.start];mr=[0.]
        turn=ev.mode in ('spin','pivot')
        sp=ev.mode=='spin';walk=ev.mode=='walk';approach=ev.mode=='side'
        prev=0.
        for e in ev.points:
            d=e.land-e.launch
            midpoint=.5*(e.u+prev)
            ct.append(e.land-.008);cx.append(midpoint)
            amt=min(e.length/86.,1.)
            # A floating foot is allowed to move only after the centre has begun travelling to the support side.
            peak=e.launch+d*(.325 if not turn else .39)
            strength=(2.49+.73*(1.-amt)) if walk else 3.31 if not turn else 2.04 if sp else 3.0
            if len(ev.points)==2:strength+=.8
            if e.close:strength+=.33
            if e.i==0 and (tag=='Y' and ev.title=='cross' or ev.title=='arrival'):strength*=.82
            support.append(peak);mx.append(-e.s*strength)
            roll.append(peak);mr.append(e.s*((2.68+1.30*amt) if walk else 1.96 if sp else 2.24))
            twist.append(e.land-.112);my.append(-e.s*(1.86+2.72*amt)*(0.35 if turn else 1.)*(.38 if e.close else 1.))
            prev=e.u
        ct.extend([last.land+.281,ev.finish]);cx.extend([1.,1.])
        support.extend([last.land+.086,ev.finish]);mx.extend([last.s*.51,0.])
        roll.extend([last.land+.054,ev.finish]);mr.extend([-.25*last.s,0.])
        twist.append(ev.finish);my.append(0.)
        w=hold(tt,ev.start,first.launch+.08,last.land+.026,ev.finish)
        pr=timed(tt,ct,cx,3.77 if sp else 3.1)
        pr[tt<ev.start+.035]=0.;pr[tt>ev.finish-.022]=1.
        use=path(ev,pr)
        # In the turn the face travels steadily into the new direction, without stopping on each footprint.
        if turn:
            base_yaw=gf(use[:,2],5.86 if sp else 5.05)
            env=hold(tt,ev.start,ev.start+.28,ev.finish-.28,ev.finish)
            use[:,2]+=env*(base_yaw-use[:,2])
        p.pose[ix]=use;p.pose[jj:]=ev.dest
        p.walking[ix]=w
        if sp:p.spin[ix]=w
        p.ph[ix,0]=timed(tt,support,mx,3.63 if not sp else 3.27)
        p.ph[ix,1]=timed(tt,twist,my,3.3)
        p.ph[ix,2]=timed(tt,roll,mr,3.42)
        p.ph[ix,3]=w*(1. if walk else 0.)
        p.ph[ix,4]=w*(1. if turn else 0.)
        for e in ev.points:
            b=bell(tt,e.land-.177,e.land+.039,e.land+.240)
            p.ph[ix,5]+=(.27+min(e.length/90.,1.)*.24)*b
            p.ph[ix,6]+=(.93 if e.i==0 else 0.)*bell(tt,e.launch-.32,e.launch-.038,e.launch+.21)
        if sp:
            # The upper notes have a head-led turn, with a weight change rather than two false toe taps.
            prep=bell(T,ev.start-1.21,ev.start-.19,ev.start+.47)
            settle=bell(T,ev.finish-.34,ev.finish+.14,ev.finish+1.03)
            p.ph[:,7]=(.68*prep+.28*settle)
            p.ph[:,8]=np.sign(ev.dest[0])*(-1.06*prep+.74*settle)
    return p
if __name__=='__main__':
    log(f'PID {os.getpid()} python flight.py，CPU 2，评估脚跟滚动、落点与踝距。')
    for tag in 'YR':
        p=choreograph(tag)
        for ev in p.steps:
            j=(T>=ev.start)&(T<=ev.finish)
            gap=norm(p.feet[j,0,:2]-p.feet[j,1,:2])
            turns=p.theta[j]-p.pose[j,2,None]
            print(tag,ev.title,'ank_gap',gap.min().round(2),'turn',round(abs(turns).max(),2),'lift',np.round([e.lift for e in ev.points],2))
