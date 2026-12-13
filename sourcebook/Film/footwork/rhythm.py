"""Sample calibrated walk phases, then plan each landing in stage coordinates."""
from staging import *
def section(v):
    return np.flatnonzero(np.diff(np.r_[0,v,0])).reshape((-1,2))
@lru_cache(None)
def walkcurve(tag):
    a=np.load(P/'clips'/'walk.npz')
    g=rig(tag);h,m=decode(g,a[tag].astype(float),a[tag+'_loc'].astype(float))
    out=[];n=151;grid=np.linspace(0.,1.,n)
    for j,s in enumerate(('.L','.R')):
        for l,r in section(a[tag+'_sole_cm'][:,j]>.36):
            if l<5 or r>=len(h['pelvis'])-5 or r-l<25:continue
            ids=np.arange(l-1,r+1)
            foot='foot'+s
            travel=-h[foot][ids,1];travel=(travel-travel[0])/(travel[-1]-travel[0])
            lift=a[tag+'_sole_cm'][ids,j];pitch=np.rad2deg(np.arcsin(np.clip(m[foot][ids,2,1],-1,1)))
            rise=h['pelvis'][ids,2];rise-=np.linspace(rise[0],rise[-1],len(rise))
            turn=yaw(m['pelvis'])[ids]*(1-2*j)
            series=poly(grid,np.linspace(0.,1.,len(ids)),np.column_stack([travel,lift,pitch,rise,turn]))
            out.append(series)
    avg=smooth(np.median(out,axis=0),3)
    avg[:,0]=np.maximum.accumulate(avg[:,0])
    avg[:,0]=(avg[:,0]-avg[0,0])/(avg[-1,0]-avg[0,0])
    avg[:,1]=np.maximum(0,avg[:,1])
    return PchipInterpolator(grid,avg,axis=0)
@lru_cache(None)
def roll_table(tag,j):
    # Pure rolling of the shoe's changing lowest material point. For +X pitch
    # dY/dtheta is the depth of that material point in the rotated shoe frame.
    alpha=np.linspace(-35.,50.,3401)
    profile=shoes(tag)[j]['profile']
    z=(profile@tr(rx(alpha)))[...,2].min(1)
    delta=np.r_[0.,np.cumsum(.5*(z[1:]+z[:-1])*np.deg2rad(alpha[1]-alpha[0]))]
    delta-=np.interp(0.,alpha,delta)
    return alpha,delta
def rolly(tag,j,px):
    return np.interp(px,*roll_table(tag,j))
def mark(tag,t0,x0,ang0,foot,sg,width,stagger):
    # World-space ankle, absolute foot yaw. .L is the positive side.
    u=np.array([sg*width,foot[1]+sg*stagger,0.])
    return x0+(rz(ang0)@u)[:2],ang0+sg*5.
def plan(tag):
    g=rig(tag);input_curve=walkcurve(tag)
    init=np.array(START[tag],float)
    pose=np.repeat(init[None,:],N,axis=0)
    feet=np.zeros((N,2,3));theta=np.full((N,2),init[2]);pitch=np.zeros((N,2))
    curves=np.zeros((N,7));walking=np.zeros(N);spinning=np.zeros(N)
    for j,s in enumerate(('.L','.R')):
        p=g.h['foot'+s];feet[:,j,:2]=init[:2]+(rz(init[2])@p)[:2];feet[:,j,2]=p[2]
    logs=[]
    for t0,t1,count,x,y,a,lead,mode,dx,dy,bow,caption in ROUTE[tag]:
        before=init.copy();dest=np.array([x,y,a],float)
        duration=t1-t0
        spin=mode=='spin';pivot=mode=='pivot';side=mode=='side'
        if spin: marks=np.array([.093,.23,.394,.556,.712,.876,1.,1.])
        elif side: marks=np.repeat(np.linspace(0.,1.,count//2+1)[1:],2)
        else:marks=np.minimum(1.,np.arange(1,count+1)/(count-1))
        assert len(marks)==count
        def path(u):
            return before+(dest-before)*u+np.sin(np.pi*u)*np.array([dx,dy,bow])
        load=min(.28,duration*.099);land=min(.44,duration*.134)
        ratios={2:[1.04,.96],3:[1.,.97,1.03],4:[1.02,.975,.965,1.04],
            7:[1.05,1.,.93,.98,1.,.99,1.05],8:[1.20,1.04,.89,.82,.8,.90,1.06,1.29]}[count]
        intervals=(duration-load-land)*np.asarray(ratios)/sum(ratios)
        start=t0+load
        ts=[t0];pkeys=[before]
        pressure=[(t0,0.,0.,0.,0.,0.,0.,0.)]
        cp=[before.copy(),before.copy()]
        for i,part in enumerate(intervals):
            j=(i+(lead=='R'))%2;s=('.L','.R')[j];sg=1-2*j
            end=start+min(.70,part*(.886 if spin else .83))
            if part>.88:
                mid=start+.46*part;start=mid-.35;end=mid+.35
            l=np.searchsorted(T,start);r=np.searchsorted(T,end)
            p0=feet[l,j].copy();ang0=theta[l,j]
            c1=path(marks[i]);c0=cp[j]
            width=(7.15 if tag=='Y' else 7.55) if i>=count-2 else (9.25 if spin else 7.8 if pivot else 5.9)
            spread=1.8 if i>=count-2 and tag=='Y' else -1.65 if i>=count-2 else 0.
            xy1,ang1=mark(tag,t0,c1[:2],c1[2],g.h['foot'+s],sg,width,spread)
            u=(T[l:r]-start)/(end-start);v=np.clip((u-.070)/.860,0,1)
            sample=input_curve(v);raw=sample[:,0]
            gate=ramp(v,0,.17)*ramp(v,1,.83)
            progress=smoothstep(v)+(raw-smoothstep(v))*gate*(.19 if spin else .59)
            phase=smoothstep(u);theta[l:r,j]=ang0+(ang1-ang0)*smoothstep(v)
            end0=rz(-c0[2])@np.r_[p0[:2]-c0[:2],0.]
            end1=rz(-c1[2])@np.r_[xy1-c1[:2],0.]
            cen=mix(c0,c1,progress)
            displacement=mv(rz(cen[:,2]),mix(end0,end1,progress))
            length=float(norm(xy1-p0[:2]))
            amount=np.clip(length/82.,.18,.94)
            # Slip prevention uses a delaying gate on both edges of each swing.
            pulse=np.sin(np.pi*u).clip(0,1)**1.15
            arc=(.68+(1.1 if spin else 1.8)*amount)*np.sin(np.pi*progress)**2
            facing=rz(cen[:,2])@X
            feet[l:r,j,:2]=cen[:,:2]+displacement[:,:2]+sg*facing[:,:2]*arc[:,None]
            shape=shoes(tag)[j]
            preload=ramp(length,20.,70.)*(0. if spin or side or pivot else 1.)
            heel_raise=13.7*preload
            if heel_raise>.01:
                rise_start=max(t0,start-.218)
                k=np.searchsorted(T,rise_start)
                early=heel_raise*ramp(T[k:l],rise_start,start)
                pitch[k:l,j]=early
                feet[k:l,j,:2]+=(rz(ang0)@Y)[:2]*rolly(tag,j,early)[:,None]
                feet[k:l,j,2]=-np.min((shape['profile']@tr(rx(early)))[...,2],axis=1)
            px=sample[:,2]*(.058+.338*amount)*(.55 if spin else .71 if side or pivot else 1.)
            alpha=ramp(u,0.,.31)
            px=(px*alpha+heel_raise*(1-alpha))*ramp(u,1.,.735)
            pitch[l:r,j]=px
            R=rz(theta[l:r,j])@rx(px)
            feet[l:r,j,:2]+=(rz(theta[l:r,j])@Y)[:,:2]*rolly(tag,j,px)[:,None]
            footz=-np.min((shape['profile']@tr(R))[...,2],axis=1)
            lift=(2.21+1.28*amount)*pulse+sample[:,1]*(.085+.245*amount)*ramp(u,0.,.37)*ramp(u,1.,.65)
            feet[l:r,j,2]=footz+lift
            feet[r:,j,:2]=xy1;feet[r:,j,2]=g.h['foot'+s][2]
            theta[r:,j]=ang1
            cp[j]=c1
            center=path(.5*(marks[i]+(marks[i-1] if i else 0.)))
            ts.append(end);pkeys.append(center)
            strength=.72+.28*amount
            z=sample[:,3]*gate*.135
            curves[l:r,2]+=z
            curves[l:r,3]+=sample[:,4]*sg*gate*.40
            pressure.append((start+.45*(end-start),-sg*(3.12 if not spin else 1.88)*strength,
                .22*amount,0.,0.,sg*.80,-sg*.95,(1. if spin else 0.)))
            logs.append(dict(time=round(float(start),4),landing=round(float(end),4),side=s[1],action=caption,
                angle_deg=round(float(angle(ang1)),2),ankle_cm=xy1.round(3).tolist(),length_cm=round(length,2)))
            start=t0+load+sum(intervals[:i+1])
        ts.append(t1);pkeys.append(dest)
        l=np.searchsorted(T,t0);r=np.searchsorted(T,t1)
        pkeys=np.array(pkeys)
        progress=key(T[l:r],list(zip(ts,[0.]+[.5*(marks[i]+(marks[i-1] if i else 0.)) for i in range(count)]+[1.])))
        pose[l:r]=np.array([path(t) for t in progress])
        pose[r:]=dest
        pressure.append((t1,0.,0.,0.,0.,0.,0.,0.))
        curves[l:r]+=key(T[l:r],pressure)
        walking[l:r]=ramp(T[l:r],t0,t0+load+.13)*ramp(T[l:r],t1,t1-land-.08)
        if spin:spinning[l:r]=walking[l:r]
        init=dest
    return SimpleNamespace(pose=pose,feet=feet,theta=theta,pitch=pitch,phrasing=curves,steps=logs,walking=walking,spin=spinning)
def plan_test(tag):
    p=plan(tag)
    dist=norm(p.feet[:,0,:2]-p.feet[:,1,:2])
    print(tag,'steps',len(p.steps),'ankle sep',round(dist.min(),2),round(T[dist.argmin()],3))
    # Body-local sole positions.
    for j in range(2):
        delta=p.feet[:,j,:2]-p.pose[:,:2]
        pos=mv(rz(-p.pose[:,2]),np.column_stack([delta,np.zeros(N)]))
        idx=np.argmin(pos[:,0]*(1-2*j));ext=np.argmax(norm(pos))
        print(j,'ankle +X min',pos[idx].round(1),round(T[idx],3),'max',pos[ext].round(1),round(T[ext],3),'yaw',np.percentile(p.theta[:,j]-p.pose[:,2],[0,100]).round(1))
    print('world speed',np.round(np.max(abs(np.diff(p.pose,axis=0)),axis=0)*60,2))
    return p
if __name__=='__main__':
    note(f'PID {os.getpid()} python rhythm.py > rhythm.log，女步态 ACCAD B03 实测步弧，逐步约束落点。')
    y=plan_test('Y');r=plan_test('R')
    print('min worlds',norm(y.pose[:,:2]-r.pose[:,:2]).min())
    note('第一轮着地和足距范围已写 rhythm.log。下一步 IK 与舞台姿态。')
