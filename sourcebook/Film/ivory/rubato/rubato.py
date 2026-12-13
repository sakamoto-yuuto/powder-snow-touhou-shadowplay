"""Local 60 Hz rubato pass. Input assets and the original player stay read-only."""
import sys
from pathlib import Path
from scipy.interpolate import PchipInterpolator as Curve
from scipy.ndimage import minimum_filter1d,distance_transform_edt
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE.parent))
import proof as book
from pose import *
ORIG=book.z
TRACK=dict(ORIG)
for k in ('q','targets','tips','wrist'):
    TRACK[k]=ORIG[k].copy()

# Each range includes head and tail room for the moving edit.
ranges=((87,135,404,446),(1190,1235,2017,2040),(5780,5850,6060,6120),
        (6870,6920,7151,7172),(7331,7350,7530,7560),(7597,7611,8596,8640),
        (10625,10680,11396,11455),(11930,11980,13775,13828),
        (14310,14390,14525,14555))
def gate(a,b,c,d):return blend((frames-a)/(b-a))*blend((d-frames)/(d-c))
mix=np.maximum.reduce([gate(*span) for span in ranges])
# Preserve existing complex inter-hand exchanges at their original timing.
for f in (2062,6541,7584):mix*=1-gate(f-33,f-18,f+9,f+16)
def spline(knots):
    data=np.array(knots)
    vals=Curve(data[:,0],data[:,1:])(np.clip(frames,data[0,0],data[-1,0]))
    return filt(vals,1.45)
def old_fk():
    rot=np.zeros((N,3,3,3))
    for a in range(0,N,300):
        k=slice(a,a+300)
        A=book.FK(k)
        rot[k]=A[:,[3,9,16],:3,:3]
    return rot
def dynamic(H,h):
    events=[e for e in notes if e['hand']=='LR'[h]]
    # Recoil is tied to the actual velocities and where their weight falls on the palm.
    impulses=np.zeros((N,5));strokes=np.zeros((N,5))
    for e in events:
        i,j=e['frame'],e['finger']-1
        impulses[i,j]=e['vel']
        strokes[i,j]=1.
    def pulse(imp,lead,width):
        x=filt(imp,width)*np.sqrt(np.pi*2)*width
        return x[np.clip(frames+lead,0,N-1)]
    energy=impulses.max(axis=1)+.17*(impulses.sum(axis=1)-impulses.max(axis=1))
    lever=(impulses@np.array([-.92,-.45,0,.50,.89]))/np.maximum(1.,impulses.sum(axis=1))
    pre=pulse(energy,6,4.6)
    down=pulse(energy,-2,4.2)
    release=pulse(energy,-12,7.2)
    roll=pulse(lever,1,7.)
    H.update(pre=pre,down=down,release=release,
             lift=pulse(impulses,8,4.2),follow=pulse(impulses,-6,6.3),
             lever=roll,blows=strokes)

# Inner lines of the opening chord sustain all four attacks. The thumb unwinds
# after the fifth finger, then the left hand travels first to clear the right.
PRELUDE=[
[(96,0,0,0,0,0,0),(135,1.5,1.9,2.3,6,6,6),(154,.65,.52,.82,3,2,5),
 (164,.19,.02,.13,.9,-.8,2.8),(170,-.14,-.10,-.09,-1.,-.6,-2.5),
 (189,-.38,-.25,.57,-2.,1.3,-3.),(225,-.02,-.38,.16,.3,-.8,2.1),
 (244,.16,-.21,.32,1.,1.,3.7),(256,.16,-.14,.67,2.,3.,3.2),
 (275,2.3,1.2,2.33,6.3,9.7,1.),(298,4.8,2.2,2.38,8.,9.,-4.3),
 (337,3.35,.84,1.08,1.,3.9,-6.),(363,3.13,-.22,.15,-1.,-1.2,-2.4),
 (379,2.40,-.03,.24,.8,-.4,-.7),(392,.83,-.45,-.37,-3.7,-1.3,3.4),(415,0,0,0,0,0,0)],
[(108,0,0,0,0,0,0),(146,.2,.91,1.15,-4.4,3.,5.),
 (162,.69,.42,.74,-1.,2.5,4.6),(170,.23,-.03,.03,.7,-.9,3.3),
 (177,-.09,-.23,-.23,1.4,-1.8,-1.2),(193,-.36,-.76,.64,.7,1.6,-4.7),
 (220,-.51,-.24,.24,-1.5,.8,-2.),(246,.17,-.16,.55,-.5,2.,2.7),
 (257,.10,-.21,.41,-1.2,1.6,3.9),(276,-1.5,.29,.71,-5.,2.6,6.7),
 (308,-1.7,1.33,2.38,-3.4,8.7,7.7),(337,.38,1.88,2.19,4.1,7.,-1.8),
 (360,.50,.92,.65,5.5,2.6,-4.1),(378,.09,.11,.23,1.3,1.,2.1),
 (389,0,0,0,0,0,0)]]
def arm_path(H,h):
    D0=rotations[:,1+h]
    w0=ORIG['wrist'][:,h].astype(float)
    active=H['force']>0
    target=ORIG['targets'][:,h].astype(float)
    sign=H['sign'];spread=H['spread']
    x,y,z=w0.T
    # Across-register motion: accelerate the elbow first, soften abrupt changes
    # in the wrist path, then let the hand rotate across the supporting keys.
    speed=filt(np.gradient(x),3.2)
    drift=np.tanh(speed/.29)
    pre,down,release,lever=[H[k] for k in ('pre','down','release','lever')]
    approach=pre-.66*down
    main=np.column_stack([.82*(filt(x,3.8)-x)+.28*drift+.29*sign*lever,
            .70*(filt(y,4.3)-y)+.20*approach-.22*release,
            .77*(filt(z,3.)-z)+.34*pre-.21*down+.43*release+.31*drift**2,
            4.2*drift-2.7*sign*lever,
            2.55*approach+1.73*drift**2-.6*release,
            5.6*sign*lever-2.24*drift])
    main*=1.-.77*spread[:,None]
    intro=gate(110,147,374,393)
    main=(1.-intro[:,None])*main+spline(PRELUDE[h])*intro[:,None]
    if not h:
        # Rebound from the bass stroke; the pitch rises while the thumb stays put.
        main+=spline([(7598,0,0,0,0,0,0),(7612,.06,.04,.04,.52,.95,.80),
                        (7620,.05,-.08,.14,1.2,1.8,.56),(7637,-.13,-.28,.42,1.63,3.,-.8),
                        (7649,-.1,-.09,.18,.6,1.1,.27),(7657,0,0,0,0,0,0)])
    if not h:
        main+=spline([(1866,0,0,0,0,0,0),(1873,.62,.36,.05,2.,.5,2.1),
                      (1877,2.22,1.51,.15,6.1,1.,2.6),(1879,1.77,1.61,1.40,4.5,1.5,2.55),
                      (1881,1.08,1.2,1.42,2.1,1.,1.3),(1885,0,0,0,0,0,0)])
    if not h:
        main[:,1]+=1.51*gate(7418,7425,7429,7437)+1.85*gate(7473,7479,7484,7489)
    else:
        main[:,1]+=.63*gate(7504,7509,7511,7516)
    main*=mix[:,None]
    vec=p[H['finger']]-p[H['hand']]
    def path(alpha):
        dx,dy,dz,yaw,pitch,roll=(main*alpha[:,None]).T
        w=w0+np.column_stack([dx,dy,dz])
        d=rz(yaw)@rx(pitch)@ry(roll)@D0
        return w,d,w[:,None]+mat(d[:,None],vec)
    # Local reach test on the closest extended phalanx. Limit over time to prevent
    # changing the depth of a held note when a different finger moves.
    zero=np.zeros(N);one=np.ones(N)
    relax=norm(path(zero)[2]-target)
    reach=np.maximum(relax+.0009,H['lens'].sum(axis=1)-.112)
    def fits(u):
        w,d,tip=path(u)
        return ((norm(tip-target)<=reach)|~active).all(axis=1)
    lo=fits(one).astype(float)
    hi=one
    if np.any(lo==0):
        for _ in range(8):
            u=.5*(hi+lo)
            ok=fits(u);lo=np.where(ok,u,lo);hi=np.where(ok,hi,u)
    alpha=np.minimum(lo,filt(minimum_filter1d(lo,13),1.86))
    w,d,mc=path(alpha)
    if h:
        main_adjust=.23*gate(7696,7699,7731,7733)+.22*gate(12048,12050,12091,12104)
    else:
        main_adjust=.21*gate(11026,11035,11041,11042)
    primary=active[:,0]
    slack=np.maximum(0.,H['lens'][0].sum()-.053-norm(target[:,0]-mc[:,0]))
    target[primary,0,0]-=sign*np.minimum(main_adjust,slack)[primary]
    # The thumb pad extends back from the nail. In a white-key octave, giving
    # it its own outside lane instead of pointing the nail at the centre prevents
    # a long contact on the next natural. The fifth finger takes the nearer edge.
    idx=np.maximum(0,H['midi']-21)
    nat=keys[idx,2]<74.5
    octave=active[:,0]&active[:,4]&nat[:,0]&nat[:,4]&((idx[:,0]-idx[:,4])==12*sign)
    octave&=(mix>.999)
    if np.any(octave):
        distance,nearest=distance_transform_edt(~octave,return_indices=True)
        buffer=distance_transform_edt(~(np.any(active,axis=1)&~octave))
        weight=blend(1.-distance/12.)*mix
        weight[octave]=1.
        ref=keys[idx[nearest[0],0],0]
        bell=H['release']-.43*H['down']
        wo=np.column_stack([ref+sign*(5.626+.007*bell),3.092+.056*bell,76.503+.059*bell])
        to=rz(sign*(35.13+.26*bell))@rx(7.11+.48*bell)@ry(sign*(-1.25+.31*bell))@H['palm']
        # Carry a portion of the octave's rotation across the following
        # non-octave attack, pivoting around the most extended engaged finger.
        # This avoids undoing the full yaw in the 4-frame gap after a wide chord.
        u,v=w.copy(),d.copy()
        disp=wo-u[nearest[0]]
        turn=Rot.from_matrix(to@tr(v)).as_rotvec()
        other=np.any(active,axis=1)&~octave
        ratio=norm(target-mc)/H['lens'].sum(axis=1)
        anchor=np.argmax(np.where(active,ratio,0),axis=1)
        _,closest=distance_transform_edt(~other,return_indices=True)
        pinvec=vec[anchor[closest[0]]]
        def place(bl):
            aim=Rot.from_rotvec(turn*bl[:,None]).as_matrix()@v
            pt=mat(v-aim,pinvec)
            alpha=blend(buffer/5.)[:,None]
            x=u+alpha*disp*bl[:,None]+(1.-alpha)*pt
            x[octave]=wo[octave]
            return aim,x,x[:,None,:]+mat(aim[:,None],vec)
        limit=np.maximum(norm(target-mc)+.0001,H['lens'].sum(axis=1)-.06)
        cap=np.ones(N)
        for _ in range(10):
            d,w,mc=place(weight*cap)
            bad=other&np.any((norm(target-mc)>limit)&active,axis=1)
            if not np.any(bad):break
            cap[bad]*=.62
        cap[bad]=0.
        cap=np.minimum(cap,filt(minimum_filter1d(cap,5),1.28))
        cap+=blend(buffer/4.)*(1.-cap)
        cap[octave]=1.
        weight*=cap
        d,w,mc=place(weight)
        for j,x,y,z in [(0,-.320,-1.286,.083),(4,16.579,-1.97,.058)]:
            point=np.stack([ref+sign*x,np.full(N,y),np.full(N,74.+z)],axis=1)
            pin=piv[idx[:,j]]
            relative=mat(rx(np.rad2deg(piano['angle'])*H['dep'][:,j]),point-pin)+pin
            target[octave,j]=relative[octave]
        # Avoid influencing the neighbouring held note before the new chord.
        different=np.any(active,axis=1)&~octave
        overstretch=(norm(target-mc)>H['lens'].sum(axis=1)-.05)&active
        print('white octave',h,octave.sum(),'excess',np.flatnonzero(np.any(overstretch,axis=1)&(weight>.01))[:21])
        if not h:
            w[:,0]-=1.10*gate(1943,1947,1948,1953)
            mc=w[:,None,:]+mat(d[:,None],vec)
        H['octave']=weight
    else:
        H['octave']=np.zeros(N)
    TRACK['targets'][:,h]=target
    H.update(mat=d,wrist=w,base=mc-w[:,None,:],target=target,amount=alpha,
             velocity=drift,flight=gate(253,286,342,389 if h else 409))
    print('reach ratio',h,np.round(np.percentile(alpha[mix>0],[0,5,25,50,90]),3))

def fingers(H,h):
    # Assign five different relaxation curves, plus a delayed passive response
    # in the two neighbours of an accented finger. Flat synchronous lifts read as a glove.
    s=H['sign'];D=H['mat'];spread=H['spread'][:,None]
    mcp=H['actual'][:,None]+H['base']
    active=H['force']>0
    chord=active.sum(axis=1)
    arrival=H['lift'];echo=H['follow']
    adjacency=np.array([[0,.46,.16,.05,.03],[.4,0,.55,.22,.10],
                        [.15,.56,0,.68,.19],[.07,.24,.75,0,.66],[.04,.12,.29,.53,0]])
    lift=(arrival-.42*echo)@adjacency
    wave=H['velocity'][:,None]
    dt=frames[:,None]-np.arange(5)*2.6
    rest=H['flight'][:,None]
    shape=np.array([.6,.32,.45,.73,.97])
    # Unfold the thumb as it approaches the next key. Inside fingers fold as the
    # wrist takes the hand forward, little finger trails and relaxes last.
    phase=blend((dt-253.-h*8.)/34.)*blend((387.+(1-h)*20.-dt)/39.)
    gather=phase*(.59+.50*shape)+.14*lift
    lead=np.sin((dt-257.)/24.+h*1.39)*rest
    free=np.empty_like(mcp)
    free[...,0]=s*(np.array([-3.14,-.76,.12,.65,1.40])*(1+.42*spread)+
                   np.array([1.56,.43,.05,-.25,-.53])*gather)
    free[...,0]-=.46*wave*(1.-.32*shape)
    free[...,1]=np.array([-5.69,-4.83,-4.93,-4.23,-3.72])
    free[...,1]+=spread*np.array([.49,.42,.69,.70,.58])
    free[...,1]+=gather*np.array([.50,.62,.76,1.08,1.04])+.26*lead*shape-.58*lift
    free[...,2]=np.array([-2.32,-2.08,-2.96,-2.41,-1.62])
    free[...,2]+=np.array([-.55,-1.0,-.82,-.93,-1.32])*gather+.52*lead+.51*lift
    free[...,2]+=.18*wave*s*np.array([-1.,-.5,.15,.9,1.15])
    free=mat((D@H['palm'].T)[:,None],free)+mcp
    # Avoid a common horizontal hard stop for elevated accidentals.
    margin=blend((-4.0-free[...,1])/1.2)
    floor=74.18+1.24*margin+np.array([.21,.46,.10,.33,.66])+.16*lift
    free[...,2]=floor+np.logaddexp(0,(free[...,2]-floor)*3.0)/3.
    # Nearest active event before/after each sample, with separate release and
    # key-preparation durations. Compute exact moving-key contacts outside the
    # plateau as well, using rotation in the physical hinge frame.
    T=frames[:,None]
    past=np.maximum.accumulate(np.where(active,T,-2*N),axis=0)
    future=np.minimum.accumulate(np.where(active,T,2*N)[::-1],axis=0)[::-1]
    j=np.arange(5)
    def contact(F):
        F=np.clip(F,0,N-1)
        i=np.maximum(H['midi'][F,j]-21,0)
        angle=np.rad2deg(piano['angle']*(press[T,i]-press[F,i]))
        return mat(rx(angle),H['target'][F,j]-piv[i])+piv[i]
    A=contact(past)
    B=contact(future)
    back=T-past;front=future-T
    # The approach peaks before key travel; the release is a smaller delayed arc.
    ua=blend((back-1.15)/np.array([10.8,8.5,9.2,10.4,12.4]))
    ub=blend((front-1.75)/np.array([14.3,12.8,13.,12.2,12.6]))
    wa=1-ua;wb=1-ub
    ratio=ua*wb/np.maximum(1.e-8,ua*wb+ub*wa)
    rapid=back+front<9
    ratio=np.where(rapid,blend(back/np.maximum(1.,back+front)),ratio)
    held=(np.maximum(wa,wb)+np.minimum(wa,wb)*(1.-np.maximum(wa,wb)))
    goal=A+(B-A)*ratio[...,None]
    tar=free+(goal-free)*held[...,None]
    engage=np.minimum(back,front)
    rising=blend((engage-.95)/2.8)
    gap=.25*blend((engage-1.)/4.)+.54*arrival+.13*echo
    high=np.maximum(A[...,2],B[...,2])
    transition=blend((norm(B-A)-1.85)/3.6)*(wa*wb>0)
    air=blend((back-.4)/3.4)*blend((front-.35)/3.5)
    arc=.56*wa*np.sin(ua*np.pi)+.93*wb*np.sin(ub*np.pi)
    tar[...,2]+=rising*arc*(.74+gap)
    tar[...,2]+=transition*air*np.maximum(0.,75.74-tar[...,2])
    # Honest clearance over the black-key caps for fingers crossing a lane.
    surface=74.14+1.29*blend((-4.24-tar[...,1])/1.10)
    shield=blend((engage-.6)/4.25)
    tar[...,2]+=shield*np.maximum(0.,surface-tar[...,2])
    tar[active]=H['target'][active]
    # Preserve spacing including the thumb-index web. The active finger wins.
    guide=tar.copy()
    unlocked=(1.-active)*(.25+.75*blend((engage-.25)/3.50))
    for it in range(7):
        tar+=unlocked[...,None]*(.78*filt(tar,1.32)+.22*guide-tar)
        X=tar[...,0]
        for i in (0,1,2,3,2,1,0):
            left,right=unlocked[:,i],unlocked[:,i+1]
            dx=(X[:,i+1]-X[:,i])*s
            adjust=s*np.maximum(0.,(1.93 if i==0 else 1.54)-dx)/np.maximum(.01,left+right)
            X[:,i]-=left*adjust;X[:,i+1]+=right*adjust
    floor=np.maximum(0.,74.13+1.22*blend((-4.14-tar[...,1])/1.2)-tar[...,2])
    tar[...,2]+=floor*blend((engage-1.3)/3.5)
    # Reserve clearance for the real pad through the pre-attack and moving
    # releases. The short drop follows the hinge once the hammer starts down.
    nearest=np.clip(np.where(front<back,future,past),0,N-1)
    k=np.maximum(H['midi'][nearest,j]-21,0)
    black=keys[k,2]>74.5
    wet=press[T,k]
    relative=np.abs(tar[...,0]-keys[k,0])
    cap=blend((-4.48-tar[...,1])/.98)*1.25
    flight=blend((relative-.47)/.83)*blend((engage-.4)/1.8)
    head=74.+np.where(black,1.25,0.)-.049*(24.+tar[...,1])*wet
    head+=np.array([.084,.064,.070,.070,.061])+.36*np.exp(-((front-2.76)/1.20)**2)
    level=head+flight*np.maximum(0.,74.33+cap-head)
    if not h:
        level[:,3]+=1.19*gate(1876,1878,1880,1883)
        level[:,0]+=1.03*gate(1877,1879,1881,1884)
        level[:,2]+=.41*gate(1879,1881,1882,1884)
        level[:,4]+=.87*gate(7607,7609,7611,7613)+.71*gate(7647,7649,7651,7654)
    else:
        level[:,0]+=.31*gate(7607,7609,7611,7613)+.18*gate(376,379,381,383)
    tar[...,2]+=np.maximum(level-tar[...,2],0.)*blend((9.-engage)/4.)
    # Correct the measured, skinned vertex envelope at free finger transitions.
    # Never introduce an offset on the plateau or change the score.
    if (BASE/'clearance.npz').exists():
        measured=np.load(BASE/'clearance.npz')['lift'][:,h]
        tar[...,2]+=measured*(~active)
    if not h:
        # With the fourth finger carrying the last B-flat, let the fifth
        # finger fold back toward the player instead of sweeping over its DIP.
        avoid=gate(1872,1877,1883,1889)
        tar[:,4,0]+=.52*avoid
        tar[:,4,1]+=1.93*avoid
        tar[:,4,2]+=.3*avoid+.066*gate(7105,7108,7109,7111)
        pull=gate(1936,1943,1947,1956)
        tar[:,1,0]-=1.25*pull
        tar[:,2,0]-=1.07*pull
        tar[:,2,1]-=.69*pull
        tar[:,3,0]-=.53*gate(1941,1945,1947,1949)
        # Bass accent. Each inside finger settles around its own resting angle
        # after the outside pair has caught the octave. Leave the two contacts fixed.
        for j,delay,up,reach in [(1,0,.59,1.05),(2,3,.32,.96),(3,6,.42,.64)]:
            lift=gate(7608+delay,7617+delay,7621+delay,7637+delay)
            yield_=gate(7614+delay,7626+delay,7640+delay,7652+delay)
            tar[:,j,1]-=reach*(.5*lift+yield_)
            tar[:,j,2]+=up*lift+.17*yield_
            tar[:,j,0]+=(j-2)*.31*yield_
    old=ORIG['tips'][:,h].astype(float)
    tar=old+(tar-old)*mix[:,None,None]
    tar[active]=H['target'][active]
    return tar-mcp,engage

def solve(H,h):
    goal,age=fingers(H,h)
    D=H['mat'];s=H['sign']
    # The metacarpal fan sets the bending plane; distal flexion follows the PIP
    # with a smaller excursion. The thumb has its own oblique opposition plane.
    for j,f in enumerate(H['finger']):
        a,b,c=H['lens'][j];u=goal[:,j]
        length=np.clip(norm(u),2.08,a+b+c-.026)
        n=unit(u)
        under=np.sqrt(np.maximum(0,a+b+c-length))
        relax=blend(age[:,j]/7.)
        d0=np.minimum(31 if j else 18,22*under)
        factor=np.array([17.4,25.6,23.3,26.6,24.2])[j]
        amount=np.minimum([20,35,32,38,34][j],factor*under)
        distal=np.deg2rad(d0+mix*(amount-d0)*(.3+.70*relax))
        if j in (0,4):
            flex=np.deg2rad(np.minimum(46. if j else 32.,under*(41. if j else 37.)))
            distal+=(flex-distal)*H['octave']
        bc=np.sqrt(b*b+c*c+2*b*c*np.cos(distal))
        aa=np.arccos(np.clip((a*a+length**2-bc**2)/(2*a*length),-1,1))
        bb=np.arccos(np.clip((length**2+bc**2-a*a)/(2*length*bc),-1,1))
        cc=np.arcsin(c*np.sin(distal)/bc)
        pole=np.array([0.,-.96,.68]) if j else np.array([-.68*s,-.18,.91])
        arc=unit(pole-n*dot(n,pole)[:,None])
        if j:
            arc=unit(np.stack([np.zeros(N),n[:,2],-n[:,1]],axis=1)+.6*arc)
            # A modest outward component carries the fifth finger over the
            # octave instead of bending all long fingers in parallel planes.
            fan=np.array([0,-.36,-.07,.19,.54])[j]
            off=mat(D@H['palm'].T,np.array([s*fan,-.56,.96]))
            along=unit(off-n*dot(n,off)[:,None])
            amount=.27+.14*relax
        else:
            off=mat(D@H['palm'].T,np.array([-s*.92,.16,.52]))
            along=unit(off-n*dot(n,off)[:,None])
            amount=.28+.43*relax
        arc=unit(arc+(amount*mix)[:,None]*(along-arc))
        if h==0 and j==4:
            little=gate(1872,1877,1883,1889)
            up_little=unit(ez-n*n[:,2:3])
            arc=unit(arc+.64*little[:,None]*(up_little-arc))
        if j in (0,4):
            up=unit(ez-n*n[:,2:3])
            arc=unit(arc+.965*H['octave'][:,None]*(up-arc))
        old=D
        for k,angle in enumerate((aa,cc-bb,cc-bb-distal),f):
            vec=n*np.cos(angle[:,None])+arc*np.sin(angle[:,None])
            turn=align(mat(D,axis[k,:,1]),vec)@D
            store(k,old,turn)
            old=turn
        sel=out[:,f:f+3].astype(float)
        ref=sel.copy()
        free=(.88*(age[:,j]>0)+.12*blend(age[:,j]/3.))[:,None,None]
        for _ in range(6):
            sel=unit(ref*(1-.88*free)+.88*free*filt(sel,1.29))
        out[:,f:f+3]=sel
def rebuild():
    global rotations
    rotations=old_fk()
    C=np.empty((N,3))
    for a in range(0,N,480):
        F=slice(a,a+480);P=book.FK(F)
        C[F]=mat(P[:,3,:3,:3],p[3])+P[:,3,:3,3]
    for h,H in enumerate(map(arm,'LR')):
        dynamic(H,h)
        arm_path(H,h)
        limb(H,C,rotations[:,0]);solve(H,h)
        bones=[*range(H['hand']-3,H['hand']+1),*range(H['finger'][0],H['finger'][-1]+3)]
        old=ORIG['q'][:,bones];new=out[:,bones]
        fixed=np.where((dot(old,new)<0)[...,None],-new,new)
        TRACK['q'][:,bones]=np.where((mix>0)[:,None,None],fixed,old)
    # Fresh FK after serialization; no need to guess endpoint positions from the solver.
    book.z=TRACK
    J=np.array([[29,32,35,38,41],[45,48,51,54,57]])
    for a in range(0,N,320):
        F=np.arange(a,min(a+320,N));F=F[mix[F]>0]
        if len(F)==0:continue
        P=book.FK(F)
        TRACK['tips'][F]=mat(P[:,J,:3,:3],tail[J])+P[:,J][...,:3,3]
        TRACK['wrist'][F]=mat(P[:,[9,16],:3,:3],p[[9,16]])+P[:,[9,16]][...,:3,3]
    hits=TRACK['active']>0
    err=norm(TRACK['tips']-TRACK['targets'])
    print('excess',np.argwhere((err>.008)&hits)[:28])
    print('max contact error',err[hits].max(),np.unravel_index(np.argmax(err*hits),err.shape))
    print('changed frames',np.sum(mix>0))
    print('finite',np.isfinite(TRACK['q']).all(),'unit err',np.max(abs(norm(TRACK['q'])-1)))
    assert np.max(err[hits])<.008
    np.savez_compressed(BASE/'candidate.npz',**TRACK)
if __name__=='__main__':rebuild()
