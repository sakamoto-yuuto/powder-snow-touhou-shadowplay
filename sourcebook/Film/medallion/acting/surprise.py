"""Q4. Hide the medal at the far hip, then offer it once the feet settle."""
from reprise import *
q3=read('medallion/acting/Q3.npz')

def walk(a,source):
    if source:
        d=dict(np.load(source))
        assert d['g'].shape==q3['g'].shape and d['g_loc'].shape==q3['g_loc'].shape
        keep=np.r_[0,1,10,11,12,17,18,19]
        a.loc=d['g_loc'].astype(float)
        a.q[:,keep]=mat(d['g'][:,keep])
        a.solve()
    a.swingdot=dot(a.p('foot.L')-a.p('foot.R'),np.array([-1.,0.,0.]))
    a.weight=smooth(np.clip((a.p('foot.L')[:,2]-a.p('foot.R')[:,2])*.17,-1.,1.),2.25)

def upper(a):
    amp=1-ease(425.71,426.66)
    stance=smooth(a.swingdot,1.53)
    delay=lag(stance,.096)
    run=gate(409.68,410.12,410.62,411.)+gate(412.28,413.35,418.53,419.31)
    vx=-smooth(np.gradient(a.loc[:,0])*60,3.3)
    tilt=curve(406,3,407.2,7,408.13,10,409.22,3,409.75,5,410.11,10,410.7,4,411.56,4,412.41,8,413.24,5,414.39,10,415.04,7,416.24,12,417.13,7,417.86,9,418.31,6,418.93,10,419.25,12,419.63,3,420.25,8,420.56,5,421.6,3,425.73,5)
    tilt+=run*(.08*(vx-lag(vx,.19))-1.4*lag(a.loc[:,2]+1,.075))+.61*swing(.74)
    yaw=curve(406,4,407.41,-3,408.61,2,410.34,-7,411.5,-1,412.47,-5,413.46,-3,414.7,1,416.55,-6,417.58,1,418.97,-8,419.56,1,420.33,-9,421,-2,425.85,-7)
    # A forward left foot draws the left shoulder back toward +X.
    yaw+=.205*lag(stance,.045)*run
    roll=curve(406,0,408.43,-4,411,2,413.3,1,416,-1.5,418.42,2,419.5,-4,420.3,1,425.8,-2)+lag(a.weight,.071)*2.43
    nod=curve(406,8,407.53,22,408.48,14,409.31,4,410.18,-3,410.72,11,411.58,4,412.68,3,413.46,-3,414.27,6,415.21,4,416.03,18,416.39,22,416.84,13,417.24,3,418,1,418.47,9,419.32,17,419.76,9,420.23,-6,420.52,-2,421,3,425.66,11)
    nod+=.49*(lag(tilt,.104)-7)+1.23*swing(.82)
    head=curve(406,-7,407.51,5,409.,-5,410.11,1,411.6,-4,413.28,1,414.84,-3,415.33,3,416.28,-9,417.32,4,418.26,0,419.3,-4,419.91,7,420.54,1,421,-3)
    cant=curve(406,1,408,5,411,-4,413.29,4,414.94,-5,416.03,6,417.36,-1,418,-4,419.82,4,420.32,-7,421,0)
    # Shape the centre line in world space, so the shoulders and head do not
    # echo the vertical rise of each planted foot.
    base=rz(-90.)
    old_world=a.world.copy()
    for name,p,r,h in [('spine',tilt*.84,yaw*.43,roll*.72),('chest',tilt,yaw,roll),('neck',lag(tilt,.096)*.76+nod*.27,head*.68+lag(yaw,.067)*.32,cant*.68),('head',nod,head+.18*delay*run,cant)]:
        target=rz(r)@ry(-p)@rx(h)@base@a.R[a.index[name]]
        a.target(name,blend(old_world[:,a.index[name]],target,amp))
    for s,t in sides:
        tip=curve(406,-1,407.61,3,409.94,0,412.41,-2,413.48,1,415.92,3,416.6,1,418.47,-2,419.17,2,419.64,-1,420.35,5,421,0)
        tip+=s*2.1*swing(.49)+.12*lag(stance,.086)*run
        a['clav'+t]=pose(amp*tip,0,s*amp*(.078*stance*run-2.))@a['clav'+t]
    a.solve()
    return stance,run

def free_arm(a,stance,run):
    # The empty hand moves opposite the left knee and checks itself on arrival.
    t='.L'
    use=1.-ease(426.49,427.16)
    d=lag(stance,.013)*run
    pause=curve(406,4,407.31,-3,408.26,8,409.69,6,410.34,-6,411.43,5,412.43,5,413.8,6,416.31,4,418.16,8,418.8,5,419.19,-4,419.55,12,419.94,5,420.31,-3,420.72,7,421.44,3,425.76,6,426.51,-8)
    arm=pause-2.+.84*d
    bend=curve(406,-18,407.8,-29,408.84,-14,410.47,-18,411.69,-13,413.74,-22,415.45,-17,416.8,-24,418.39,-19,419.14,-26,419.62,-11,420.5,-20,425.92,-15,426.88,-35)
    bend+= .10*lag(d,.084)-10.-6.3*pulse(418.72,419.35,419.85)
    out=curve(406,9,409,11,412,8,416,10,418.92,8,420.27,12,425.8,10,426.8,6)+.82*swing(.78)
    twist=curve(406,4,408.27,17,409.33,9,413.74,4,415.24,-4,417.24,9,419.27,22,420.46,11,426.83,3)
    w=curve(406,-2,408.12,7,410.41,0,412.17,4,414.1,-2,416.67,1,418.79,4,419.17,-5,419.53,4,420.37,-3,425.52,2)
    # Subtract independent ribcage pitch to hang from the shoulder.
    upper=pose(arm+6,8+1.6*swing(.44),out)
    for name,m in [('upper_arm',upper),('forearm',pose(bend,twist,-3)),('hand',pose(w+.26*lag(d,.12),3.,-2+2.*swing(.76)))]:
        a[name+t]=blend(a[name+t],m,use)
    a.solve()
    j=a.index['thumb.01.L'];old=a.q[:,j:j+15].copy()
    digits(a,1,t,np.zeros(N))
    a.q[:,j:j+15]=blend(old,a.q[:,j:j+15],use)
    a.solve()

def hide(a,out):
    M=q3['medal'][:,:3,:3].astype(float)
    p=q3['medal'][:,:3,3].astype(float)
    F=read('medallion/grips.npz')
    ref=np.diag([-1.,1.,1.])
    reveal=ease(425.96,426.89)
    carry=1-reveal
    x=curve(406,11.1,407,12.7,408.45,10.2,409.7,12.5,410.56,11.3,412.4,12.9,413.48,11.2,415.37,13.4,416.29,10.9,418.37,11.7,419.43,13,420.21,11.8,421.5,11.4,425.78,12.,426.21,9,426.65,1)
    y=curve(406,21.1,407.94,22.4,409.36,21.1,412,22.1,415,20.8,416.48,21.5,419.87,22.6,420.27,21.1,425.7,21.6,426.22,23.5,426.66,24.1)
    z=curve(406,51.2,407.76,54.1,409.21,51.,410.37,52.1,411.9,50.8,413.21,51.5,414.93,50.8,416.53,52.3,418.8,51.2,419.37,53.2,420.25,50.7,421.62,52,425.8,52,426.55,56)
    d=smooth(lag(a.swingdot,.125),2.54)
    offset=xyz(x-1.72-.069*d,y-1.07+.43*swing(.57),z-4.22+lag(a.weight,.13)*.84+.51*swing(.7))
    # The arm and paper have their own pendulum. Keep the disk beyond the bow.
    pos=mix(a.loc+offset,p,reveal)
    pos[:,1]+=3.1*pulse(425.93,426.39,426.84)
    yaw=-41+3.4*swing(.42)+.12*d
    tilt=39.7+2.9*swing(.56)+.13*lag(d,.101)
    R=blend(rz(yaw)@rx(tilt)@ry(3.5*swing(.38)),M,reveal)
    change=T<426.9
    for key in ['cord','cord_verts']:
        v=q3[key].astype(float)
        out[key][change]=(((v-p[:,None])@M)@tr(R)+pos[:,None])[change]
    out['medal'][change]=M4(pos,R)[change]
    A='upper_arm.R';E='forearm.R';H='hand.R'
    original=poseq(q3,'G')
    shift=ry(29.+1.6*swing(.56)+.065*d)
    # Interpolate the rim angle on its circle rather than the straight
    # chord through the paper. Keep the entire grip as one rigid transform.
    palm=ref@F['Gr']@ref
    axis=R@blend(shift@palm,tr(M)@original.w(H),reveal)
    goal=pos+mv(axis,palm.T@ref@F['Gp'])
    shoulder=a.p(A)
    ray=unit(goal-shoulder)
    swivel=84.+6.7*swing(.71)+.18*lag(d,.06)-39.*ease(425.91,426.72)
    pole=mv(matrix(ray*swivel[:,None]),np.array([0.,1.,0.]))
    e=original.p(E)-shoulder
    pole=mix(pole,unit(e-ray*dot(e,ray)[:,None]),reveal)
    a.ik(-1,goal,pole,axis,1-ease(426.91,427.12))
    mask=T<426.94
    print('hold wrist',np.percentile(norm(rotvec(a[H][mask])),[0,50,95,100]),'max reach',norm(goal-shoulder)[mask].max(),'max fit err',norm(a.p(H)-goal)[mask].max())
    digits(a,-1,'.R',np.ones(N))
    j=a.index['thumb.01.R']
    a.q[:,j:j+15]=blend(a.q[:,j:j+15],original.q[:,j:j+15],ease(426.82,427.1))
    a.solve()

def depart(a):
    f=-(a.w('pelvis')@a.R[1].T)[:,:,1]
    steps=smooth(dot(a.p('foot.L')-a.p('foot.R'),f),1.64)
    # Start reversing the arms on the first pivot. The wrists pass the ribs
    # just after the matching ankles cross, then the loose fingers catch up.
    active=gate(435.06,435.58,438.51,439.4)
    lean=curve(435.33,0,435.83,2.,436.29,7.5,436.74,9.4,437.39,10.8,437.87,7.6,438.41,3.,439.11,0)
    tilt=matrix(unit(np.cross(Z,f))*lean[:,None])
    head=a.w('head').copy()
    a.target('spine',tilt@a.w('spine'))
    a.solve()
    a.target('head',blend(a.w('head'),head,.58*active))
    a.solve()
    for s,t in sides:
        swing=s*.84*lag(steps,-.01)
        turn=gate(435.22,435.69,436.21,436.74)
        open_=7.+5.7*turn+.87*swing*.085
        bend=-25.+.22*lag(swing,.04)-21.*ease(436.05,436.79)
        upper=10.+swing+3.*turn+9.*ease(436.04,436.71)
        wrist=1.+.28*lag(swing,.067)
        for k,rot in [('upper_arm',pose(upper,s*(9+turn*5),s*open_)),('forearm',pose(bend,s*(9+turn*4),-s*2.6)),('hand',pose(wrist,s*2,-s*4.))]:
            a[k+t]=blend(a[k+t],rot,active)
    a.solve()

def sweep(a):
    f=-(a.w('pelvis')@a.R[1].T)[:,:,1].copy()
    f[:,2]=0
    f=unit(f)
    for s,t in sides:
        active=gate(435.02,435.25,438.73,439.35)
        if s>0:active+=1.-ease(426.4,427.03)
        A='upper_arm'+t;E='forearm'+t;H='hand'+t
        lateral=np.cross(Z,f)*s
        h=a.p(A);e=a.p(E)
        # The elbow passes just clear of the ribs even when the fingers
        # swing in front of the skirt and no longer set the lateral limit.
        across=(a.w('chest')@a.R[3].T)[:,:,0]*s
        toward=dot(e-a.p('chest'),across)
        elbow=smooth(np.clip(12.15-toward,0.,9.)*3.24,2.4)*active
        axis=unit(np.cross(unit(e-h),across))
        a.target(A,matrix(axis*elbow[:,None])@a.w(A))
        a.solve()
        need=np.zeros(N)
        for n in [H,'thumb.03'+t,'index.03'+t,'middle.03'+t,'little.03'+t]:
            pt=(a.p(n) if n==H else a.tip(n))-a.loc
            skirt=np.clip(17.2-.51*(pt[:,2]-54.),10.5,23.4)+(2.4 if n==H else 1.25)
            dx=dot(pt,f);dy=dot(pt,lateral)
            target=np.sqrt(np.maximum(0.,skirt**2-dx**2))
            need=np.maximum(need,np.where(target>0,target-dy,0.))
        degrees=smooth(np.maximum(0.,need)*1.68,2.52)*active
        axis=unit(np.cross(unit(e-h),lateral))
        a.target(A,matrix(axis*degrees[:,None])@a.w(A))
        a.solve()
        print('open',t,degrees.max(),T[np.argmax(degrees)])

def build(name,walkfile=None):
    assert name not in ('Q.npz','Q2.npz','Q3.npz')
    log(f"本机 PID {os.getpid()} {sys.executable} {' '.join(sys.argv)}，勿停。")
    out={k:v.copy() for k,v in q3.items()}
    a=poseq(q3,'G')
    walk(a,walkfile)
    phase,run=upper(a)
    free_arm(a,phase,run)
    hide(a,out)
    depart(a)
    sweep(a)
    follow_through(a)
    q=quat(a.q)
    # Choose the common quaternion hemisphere inside the unchanged exchange.
    anchor=round((430.-406.)*60)
    q*=np.where(dot(q[anchor],q3['g'][anchor])<0,-1.,1.)[:,None]
    idx=np.ix_(T<427.18,np.r_[2:10,13:17,20:26,27:42,43:58])
    out['g'][idx]=q[idx]
    idx=np.ix_((T>=435.02)&(T<439.42),np.r_[2:10,14:17,20:24])
    out['g'][idx]=q[idx]
    if walkfile:
        d=dict(np.load(walkfile))
        idx=np.ix_(T<=420.8,np.r_[0,1,10,11,12,17,18,19])
        out['g'][idx]=d['g'][idx]
        out['g_loc'][T<=420.8]=d['g_loc'][T<=420.8]
    assert np.array_equal(out['g'][(T>=432.2)&(T<=434.8)],q3['g'][(T>=432.2)&(T<=434.8)])
    assert dot(out["g"][1:],out["g"][:-1]).min()>.97
    np.savez(here/name,**out)
    log(f"PID {os.getpid()} 写入 {here/name}，下一步拍摄。")
if __name__=='__main__':build(*sys.argv[1:])
