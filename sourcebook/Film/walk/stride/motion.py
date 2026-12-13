"""Accad and 100STYLE based, male-T shoe-aware locomotion. All units cm / frames."""
from common import *
from scipy.ndimage import gaussian_filter1d, minimum_filter1d
from scipy.sparse import diags,eye,vstack
from scipy.sparse.linalg import spsolve
sides=('.L','.R')
# Heel frame, last loaded toe frame, flat ankle x/y and direction of the soles.
# The off-screen lead and tail beats preserve the velocity at a shot boundary.
contacts={
'intro':[
[(-24,28,3.5,6,6),(62,111,1.7,-122,7),(144,194,-.2,-249,5),(226,279,.4,-376,7),(315,383,3.8,-497,8),(414,533,10,-558,12),(559,890,14,-548,68)],
[(-64,-18,-10,67,-6),(20,70,-10,-57,-7),(103,151,-12,-186,-5),(185,233,-13,-313,-7),(271,324,-12,-438,-6),(366,572,-9,-549,-2),(599,899,-3.6,-565,48)]],
'lane':[
[(-91,-23,3,70,10),(21,92,13,-45,10),(136,212,11,-173,6),(252,494,7.7,-241,5)],
[(-37,35,-5,10,-3),(79,150,-1,-109,-4),(196,398,-7.4,-235,-7)]],
'snow':[
[(-43,-12,-1,68,8),(13,46,11,-59,10),(70,103,9,-190,6),(126,160,6,-319,6),(184,218,1,-449,5),(243,277,2,-577,6),(301,339,10,-705,8)],
[(-16,18,-5,5,-4),(41,74,-2,-124,-5),(98,132,-6,-255,-4),(155,189,-10,-384,-7),(214,247,-14,-514,-8),(272,306,-8,-641,-6)]],
'shadowt':[
[(-60,41,7,1,7),(73,350,8.5,-37,8)],
[(-80,350,-8.6,4,-7)]],
'idle':[[(-60,480,7.2,-2,10)],[(-60,480,-8.8,6,-9)]]}
def ramp5(t):
    t=np.clip(t,0,1)
    return t**3*(10-15*t+6*t*t)
def interpolate(t,*xy):return PchipInterpolator(*np.asarray(xy).T)(np.clip(t,xy[0][0],xy[-1][0]))
def shadow():
    # Final captured PFW approach, drawn out in the hesitation. The support foot stays behind.
    t=np.arange(195)/60.
    tau=interpolate(t,(0,3.18),(.53,3.44),(.94,3.78),(1.26,4.18),(1.87,4.67),(2.49,5.16),(3.24,5.75))
    a=capture('lane'); clock=CubicSpline(a.t,a.source_time)(tau)
    take=lambda x:CubicSpline(a.t,x,axis=0)(tau)
    a.r={n:matclean(take(x),0) for n,x in a.r.items()}
    a.hip=take(a.hip)
    a.ankle={n:take(x) for n,x in a.ankle.items()}
    a.source_time=clock;a.t=t;a.slug='shadowt'
    return a
def scaled(g,a):
    return (norm(g.d['thigh.L'])+norm(g.d['shin.L']))/a.leg
def make_steps(g,a,m,idx):
    """Integral of the rubber profile gives heel rotation -> flat -> toe pivot exactly."""
    sl=a.slug;steps=contacts[sl][idx];s=sides[idx];side=1.-2.*idx
    k=np.arange(len(a.t));n=len(k)
    qYaw=np.full(n,steps[0][4],float); pitch=np.zeros(n);roll=pitch.copy();clear=pitch.copy()
    path=np.tile(steps[0][2:4],(n,1)).astype(float)
    for (touch,off,x,y,heading),(strike,settle,x1,y1,h1) in zip(steps,steps[1:]):
        if strike<0 or off>=n:continue
        sw=strike-off;u=(k-off)/sw; v=np.clip(u,0,1)
        short=sl=='shadowt' or (sl=='intro' and off>=380) or (sl=='lane' and off>200)
        turn=sl=='intro' and off>=500
        tiny=turn or sl=='shadowt'
        source=(a.ankle[s]-a.hip[0])*scaled(g,a)
        if off>=0 and strike<n and not turn:
            trace=source[:,1]
            raw=(trace-trace[off])/(trace[strike]-trace[off])
            rate=np.clip(raw,0,1)
            rate=.71*rate+.29*ramp(v,0,1)
        else:rate=ramp(v,0,1)
        # Blend the captured horizontal velocity to zero at the rolling contact.
        rate*=ramp(v,0,.16);rate+=ramp(v,.83,1)*(1-rate)
        rate=np.where(u<0,0.,np.where(u>1,1.,rate))
        if tiny:rate=ramp5(v)
        drift=ramp5(v)
        path[:,0]+=(x1-x)*drift
        path[:,1]+=(y1-y)*rate
        # A small outward arc measured across the passing leg.
        lateral=np.sin(np.pi*v)**2
        path[:,0]+=side*(2.4 if turn else .97 if not tiny else 1.5)*lateral
        qYaw+=(h1-heading)*ramp5(np.clip((v-.035)/.925,0,1))
        qYaw+=side*(2.7 if not turn else 1.4)*lateral
        roll+=side*(1.9 if not tiny else 1.4)*lateral
        # Retain between-step asymmetry and shorten the last step as the walk comes to rest.
        speeds={'lane':(35,40,12.5,2.0),'intro':(38,42,14.5,2.45),'snow':(40,46,15.,3.05)}
        end,peak,toe,lift=speeds.get(sl,(10,14,6,2))
        if sl=='intro' and off>310:end,peak,toe,lift=34,39,12,2.25
        if short:end,peak,toe,lift=24,27,4,1.48
        if tiny:end,peak,toe,lift=6,11,5,1.6
        if turn:end,peak,toe,lift=4,7,3,1.45
        if sl=='intro' and strike==315:toe=15;lift=2.3
        variation=1.+.037*np.cos(.086*off)
        end*=variation;peak*=variation;toe*=variation
        # The trailing heel releases gradually, before the opposite leg arrives.
        up=(.80 if not tiny else .48)*sw
        down=(.27 if not tiny else .33)*sw
        before=interpolate(k,(off-up,0),(off-.56*up,.178*end),(off-.21*up,.63*end),
                  (off,end),(off+.15*sw,peak),(off+.33*sw,.82*peak),
                  (off+.56*sw,.28*peak),(off+.68*sw,.01*peak),
                  (off+.88*sw,-toe*1.15),(strike,-toe),(strike+.67*down,-.17*toe),(strike+down,0))
        pitch+=before
        # At passing the sole runs closer to the floor than the heel, with toe clearance.
        gap=interpolate(v,(0,0),(.12,.42),(.29,.82),(.54,.55),(.67,.68),(.83,.95),(.94,.26),(1.,0))
        if sl=='intro' and strike==315:gap+=.34*ramp(v,.64,.81)*ramp(v,.98,.88)
        if tiny:gap=lateral
        clear+=lift*gap
    # The shoe mesh is modelled with a permanent outward splay. Remove it from the pitch axis.
    mat=rz(qYaw)@rx(pitch)@ry(roll)@rz(-side*13.35)
    sole=outsole(g,s)@tr(mat)
    dz=-sole[...,2].min(1)
    _,_,zone=support.steps(sole[:,None])
    # Smooth the ankle passage over the moment at which the lowest vertex changes.
    rise=dz+clear
    airborne=ramp(clear,.16,1.1)
    curve=smooth(rise,1.85)
    lift=np.maximum(0.,airborne*(curve-rise))
    rise+=lift;clear+=lift
    # Integrate changing points of support under the heel and toe.
    # Each swing has zero horizontal correction when the shoe reaches its next flat pose.
    velocity=(np.diff(sole[:,:,:2],axis=0)*.5*(zone[1:,0]+zone[:-1,0])[...,None]).sum(1)
    # Reference the roll at the nearest flat pose even when the clip opens mid-step.
    corr=np.vstack((np.zeros(2),-np.cumsum(velocity,axis=0)))
    flats=np.flatnonzero((abs(pitch)<1e-6)&(clear<1e-6))
    corr-=np.stack([np.interp(k,flats,corr[flats,j]) for j in [0,1]],axis=-1)
    # Re-lock the same vertex after blending the support integral during swing.
    point=np.column_stack([path+corr,rise])
    d,f,z=support.steps((sole+point[:,None])[:,None])
    w=ramp(np.maximum(clear[:-1],clear[1:]),.76,.27)
    # Minimise the jerk of the actual trajectory instead of the jerk of a correction.
    D1=diags([-1.,1.],[0,1],shape=(n-1,n)).tocsr()
    D2=(D1[1:]-D1[:-1]).tocsr()
    D3=(D2[1:]-D2[:-1]).tocsr()
    K=(450.*D2.T@D2+3000.*D3.T@D3)
    W=diags(w*500000.)
    weight=diags(1.+8.*ramp(clear,1.,0.))
    errors=spsolve((weight+K+D1.T@W@D1).tocsc(),-D1.T@W@d[:,0,:2]-K@point[:,:2])
    point[:,:2]+=errors
    m['foot'+s]=mat
    return point,clear,qYaw
def torso(g,a,m):
    sl=a.slug;k=np.arange(len(a.t));t=a.t
    src=a.r
    h=(a.hip-a.hip[0])*scaled(g,a)
    loc=h.copy()
    # The captured pelvis includes a slow drift as the actor crosses the calibration volume.
    # Restore lateral weight shift over the slightly wider winter shoes.
    limit={'intro':411,'lane':238,'snow':290,'shadowt':95,'idle':299}[sl]
    active=ramp(k,limit+27,limit-19) if sl!='snow' else np.ones_like(k)
    if sl=='idle':active[:]=0
    stride={'lane':36,'snow':18,'intro':27,'shadowt':29,'idle':50}[sl]
    def band(x):return x-smooth(x,stride)
    hip=ang(src['pelvis']);thorax=ang(src['chest']);hd=ang(src['head'])
    if sl=='lane':loc[:,1]*=.962
    if sl=='snow':loc[:,1]*=1.003
    loc[:,0]+=(.41 if sl=='intro' else .18)*band(h[:,0])*active
    loc[:,2]=-2.+band(h[:,2])*.77
    roll=hip[:,1]
    # Mocap strongly canted to one side pulls the stance knee down for several frames.
    roll=.64*band(roll)*active+.14*roll
    hipPitch=.58*band(hip[:,0])-3.7
    hipYaw=.71*band(hip[:,2])*active
    chestPitch=.47*band(thorax[:,0])+8.7
    chestRoll=.69*band(thorax[:,1])+.08*thorax[:,1]
    lag=lambda x,d:np.interp(k-d,k,x)
    chestYaw=.52*band(thorax[:,2])-.65*lag(hipYaw,1.85)
    def keys(*p):return interpolate(k,*p)
    def fade(x,y,w):return x+(y-x)*w
    if sl=='intro':
        stop=ramp(k,361,430)
        loc[:,1]=fade(loc[:,1],keys((350,-510),(401,-546),(421,-554),(441,-559.8),(463,-559.1),(506,-559.7),(536,-558.3),(566,-556.3),(604,-557.6),(644,-559.2),(680,-558.6)),stop)
        loc[:,0]=fade(loc[:,0],keys((360,-1),(399,-4.4),(414,-3.9),(439,.3),(460,1.1),(494,-.3),(514,-1.4),(532,-5.4),(543,-5.8),(557,-2.3),(573,4.5),(584,8.1),(606,8.9),(629,6.45),(657,5.95),(680,6.65)),stop)
        loc[:,2]=fade(loc[:,2],keys((379,-1.8),(406,-1.45),(422,-1.05),(448,-.64),(485,-.75),(512,-.81),(533,-1.74),(548,-1.08),(564,-1.91),(583,-.93),(602,-1.6),(630,-.76),(665,-.6),(680,-.76)),stop)
        hipYaw+=keys((0,-2),(118,.7),(273,-1),(326,1),(369,4),(409,7),(445,3.1),(507,2.6),(530,9.5),(551,28),(569,40),(594,53),(615,57),(642,55),(680,55.5))
        roll+=keys((0,.3),(301,0),(372,1.25),(406,1.1),(447,-.8),(513,.4),(541,2),(564,-.5),(583,-2.1),(606,.7),(641,-.1),(680,-.3))
        chestPitch+=keys((0,.8),(103,1.7),(276,.55),(335,-.2),(369,.9),(401,.5),(429,1.7),(462,-1.7),(492,-1.4),(526,-2.6),(552,-4.9),(581,-4),(620,-4.8),(680,-4.15))
        chestYaw+=keys((0,-1.6),(179,.5),(292,-1.6),(345,1),(377,-.1),(417,5),(443,1),(477,5),(498,4.8),(516,10),(529,18),(550,44),(577,62),(600,68),(620,69.3),(639,67.7),(680,68.3))
        chestRoll+=keys((0,.3),(330,0),(446,-.6),(474,-2.2),(504,-1.3),(544,2),(568,-1.3),(605,.5),(680,-.24))
        # The tiny ear turn precedes the larger reorientation. Catch, hold, then release.
        gaze=keys((0,-4),(105,2),(162,1.5),(232,-2.1),(277,-1.6),(315,.4),(347,5.2),(390,3.8),(436,4.2),(450,7.5),(468,17.9),(487,18.5),(505,21),(526,52),(547,78),(557,83.6),(580,84.9),(601,88.5),(628,91.6),(653,89.8),(680,90.6))
        chin=keys((0,10),(87,15.4),(168,13),(257,14.8),(305,13.6),(322,9.6),(344,10.7),(411,8.8),(438,10.3),(467,6.8),(493,7.7),(521,.1),(550,-5.4),(574,-4.1),(610,-6.2),(646,-5.6),(680,-5.8))
        bank=keys((0,-.3),(151,1.7),(262,-1.2),(351,2.7),(416,2.1),(446,.7),(466,-6.8),(491,-5.6),(519,-1.25),(537,2.35),(571,-1.2),(608,-.1),(680,-.7))
    elif sl=='lane':
        loc[:,0]-=.18*band(h[:,0])
        loc[:,0]+=keys((0,0),(177,0),(226,-1.2),(251,-.9),(275,2.85),(294,2.6),(321,1.2),(354,.65))
        loc[:,1]=fade(loc[:,1],keys((232,-227),(253,-235),(274,-239),(292,-241.3),(310,-240.65),(354,-240.9)),ramp(k,210,265))
        loc[:,2]=fade(loc[:,2],keys((195,-2.35),(224,-1.1),(243,-.73),(263,-1.14),(281,-1.23),(306,-.89),(343,-.8),(354,-.87)),ramp(k,195,240))
        hipYaw+=keys((0,5),(56,3),(152,-1.7),(203,-2.8),(252,1),(305,-3.2),(354,-3.9))
        chestYaw+=keys((0,7),(60,1),(203,-1),(242,1.75),(290,-4.8),(354,-6.1))
        chestPitch+=keys((0,-2.2),(118,.76),(212,3.2),(262,3.45),(310,-.85),(354,-2.1))
        chin=keys((0,9),(91,13),(155,17.2),(213,18.3),(253,17.1),(274,17.65),(309,10.8),(354,8.4))
        bank=keys((0,-1),(108,.5),(196,2.6),(249,1),(281,.8),(354,-2.1))
        gaze=keys((0,4),(80,-.4),(147,-1.9),(215,-5.5),(271,-4.1),(313,2),(354,4.1))
    elif sl=='snow':
        hipYaw+=keys((0,1.7),(91,-.9),(175,-3),(236,.57),(290,5.7))
        chestYaw+=keys((0,4),(92,-.75),(170,-1.5),(217,-.8),(290,4.5))
        chestPitch+=keys((0,-3),(73,-.5),(141,1.25),(235,-.7),(290,-2.8))
        chin=keys((0,-3.8),(55,4.65),(138,10.9),(213,7.5),(260,.15),(290,-1.8))
        gaze=keys((0,8.5),(64,3.5),(127,-1.5),(192,-2.8),(256,3.9),(290,6.8))
        bank=keys((0,.7),(61,-.65),(133,.8),(210,-1.3),(290,-.2))
    elif sl=='shadowt':
        # One delayed half step. Catch weight on the right before reaching.
        loc[:,0]=keys((0,0),(17,-1.1),(36,-4.4),(52,-5.1),(67,-2.9),(83,.9),(103,3.8),(123,3.3),(165,.27),(194,-.4))
        loc[:,1]=keys((0,0),(16,-.37),(34,-1.73),(54,-6.4),(77,-16.8),(100,-22.2),(127,-21.5),(169,-13.67),(194,-13.2))
        loc[:,2]=keys((0,-.8),(23,-1.3),(48,-1.7),(69,-2.62),(87,-3.4),(104,-3.1),(130,-2.84),(166,-3.75),(194,-3.63))
        hipYaw=keys((0,1.5),(38,-.4),(63,-6.3),(85,-5.6),(129,-3.1),(194,-7.5))
        roll=keys((0,.5),(26,1.25),(45,1.9),(76,-1.4),(98,-2),(141,-.4),(194,-.18))
        chestYaw=keys((0,-2),(35,-1.9),(71,6.7),(96,10.1),(119,9.15),(157,2.6),(194,1.3))
        chestPitch=keys((0,6.67),(26,5.85),(48,8.93),(79,10.36),(95,9.3),(140,6.33),(170,4.8),(194,5.2))
        gaze=keys((0,6),(33,9),(64,11),(94,13),(144,9),(194,8.3))
        chin=keys((0,-5),(31,-8),(74,-10),(108,-10.5),(130,-9.1),(159,-3.3),(180,-4.72),(194,-5.68))
        bank=keys((0,-3),(43,-1),(82,.6),(138,.9),(170,-2),(194,-2.2))
    else:
        b=t*np.pi*.4
        loc=periodic(h*.59)
        loc[:,0]+=1.3*np.sin(b-.2)+.38*np.sin(2*b-.33)
        loc[:,1]+=.61*np.sin(b+.4)
        loc[:,2]=-.75+np.sin(b-.77)*.12+.063*np.cos(2*b)
        hipYaw=.7*periodic(hip[:,2])+1.85*np.sin(b-.17)
        roll=.76*np.sin(b-.36)-.42
        chestYaw=.7*periodic(thorax[:,2])-.47-1.82*np.sin(b-.5)
        chestPitch=7.5+.52*periodic(band(thorax[:,0]))+1.23*np.cos(b+.3)
        chestRoll=1.02*np.sin(b+.6)-.41
        chin=13.6+.19*periodic(band(hd[:,0]))+.72*np.cos(b)
        gaze=-.57+1.12*np.sin(b)
        bank=-1.6+.38*np.sin(b+.4)
        hipPitch=periodic(hipPitch)
    if sl in ['intro','lane','snow']:
        gaze+=.38*band(hd[:,2])*active
        chin+=.53*band(hd[:,0])*active
        bank+=.37*band(hd[:,1])*active
    m['pelvis']=rz(hipYaw)@ry(roll)@rx(hipPitch)
    m['chest']=rz(chestYaw)@ry(chestRoll)@rx(chestPitch)
    m['spine']=blendrot(m['pelvis'],m['chest'],.53)
    m['head']=rz(gaze)@ry(bank)@rx(chin)
    m['neck']=blendrot(m['chest'],m['head'],.49)
    loc[:,:2]-=loc[:1,:2].copy()
    return loc
def place_legs(g,a,m,loc):
    sl=a.slug;n=len(loc);k=np.arange(n)
    f=[make_steps(g,a,m,j) for j in (0,1)]
    p,z,heading=map(np.stack,zip(*f))
    for s in sides:
        for b in ('thigh','shin'):m[b+s]=np.broadcast_to(I,(n,3,3))
    hips=fk(g,m)
    L,H=norm(g.d['thigh.L']),norm(g.d['shin.L'])
    target=loc.copy()
    # Fit arch of the pelvis to both knees at once. Unknowns are a vertical and horizontal
    # trajectory, plus a small longitudinal trim of each free foot.
    E=eye(4*n,format='csr')
    D1=diags([-1.,1.],[0,1],shape=(n-1,n)).tocsr()
    D2=(D1[1:]-D1[:-1]).tocsr()
    D3=(D2[1:]-D2[:-1]).tocsr()
    R,Y0,A,B=[E[j*n:(j+1)*n] for j in range(4)]
    x=np.zeros(4*n)
    low=5.75 if sl=='lane' else 7.
    factor=.76 if sl=='snow' else 1.3
    airborne=ramp(z,.28,1.31)
    A,B=diags(airborne[0])@A,diags(airborne[1])@B
    G=vstack([R*1.4,Y0*.72,E[2*n:3*n]*.57,E[3*n:]*.57,D1@R*4,D1@Y0*7,D2@R*55*factor,D2@Y0*70,
              D2@A*11,D2@B*11,D3@R*52*factor,D3@Y0*91]).tocsr()
    g0=np.concatenate([np.zeros(4*n),np.zeros(n-1),np.zeros(n-1),D2@loc[:,2]*55*factor,D2@loc[:,1]*70,
                       np.zeros((n-2)*2),D3@loc[:,2]*52*factor,D3@loc[:,1]*91])
    for rep in range(0 if sl=='idle' else 12):
        J=[G];v=[G@x+g0]
        for j,s in enumerate(sides):
            d=p[j]-target-hips['thigh'+s]
            d[:,2]-=x[:n];d[:,1]-=x[n:n*2]
            d[:,1]+=airborne[j]*x[(j+2)*n:(j+3)*n]
            c=(dot(d,d)-L*L-H*H)/(2*L*H)
            th=np.arccos(np.clip(c,-1,.9935))
            ang0=np.degrees(th)-np.maximum(c-.9935,0)*180/np.pi/np.sin(th)
            rate=-180/np.pi/(L*H*np.sin(th))
            jac=diags(rate*(-d[:,2]))@R+diags(rate*d[:,1])@((A if j==0 else B)-Y0)
            source_angle=np.arccos(np.clip(dot(a.r['thigh'+s][:,:,2],a.r['shin'+s][:,:,2]),-1,1))*180/np.pi
            if sl=='intro':source_angle*=ramp(k,441,400)
            if sl=='shadowt':source_angle*=0
            ref=.91*source_angle
            weight=(.095*airborne[j]+.145*(1-airborne[j]))*ramp(ref,0,8)
            weights=np.clip((low+1.-ang0),0,1)*3.8
            J.extend([D2@jac*(2.34*factor),D3@jac*(1.74*factor),D1@jac*.19,diags(weights)@jac,diags(weight)@jac])
            v.extend([D2@ang0*(2.34*factor),D3@ang0*(1.74*factor),D1@ang0*.19,np.minimum(0,ang0-low)*3.8,(ang0-ref)*weight])
        SYS=vstack(J).tocsc()
        x-=.70*spsolve((SYS.T@SYS).tocsc(),SYS.T@np.concatenate(v))
    loc[:,2]+=x[:n];loc[:,1]+=x[n:2*n]
    for j in range(2):p[j,:,1]+=airborne[j]*x[(j+2)*n:(j+3)*n]
    for j,s in enumerate(sides):
        d=p[j]-loc-hips['thigh'+s]
        limit=np.sqrt(np.maximum(0,(L+H-.06)**2-norm(d[:,:2])**2))+d[:,2]
        loc[:,2]+=np.minimum(limit,0)
    for j,s in enumerate(sides):
        d=p[j]-loc-hips['thigh'+s];axis=unit(d);D=norm(d)
        far=(L*L-H*H+D*D)/(2*D);height=np.sqrt(L**2-far**2)
        # Avoid a knee flip in extension. Toe direction and the pelvis agree on the knee plane.
        aim=heading[j]*.44+yaw(m['pelvis'])*.56+(1-2*j)*1.6
        fwd=rz(aim)@(-Y)
        plane=unit(fwd-dot(fwd,axis)[:,None]*axis)
        line=axis*far[:,None]+plane*height[:,None]
        hinge=unit(np.cross(axis,plane))
        for name,vec in [('thigh',line),('shin',d-line)]:
            b=name+s
            m[b]=frame(-hinge,vec)@frame(X,g.d[b]).T
    loc[:,:2]-=loc[0,:2].copy()
    return p
def create(sl):
    g=model();a=shadow() if sl=='shadowt' else capture(sl);m=support.upper(g,a)
    loc=torso(g,a,m)
    place_legs(g,a,m,loc)
    from armature import choreograph
    choreograph(g,a,m)
    return g,a,m,loc
def save(sl,out):
    g,a,m,loc=create(sl);q=exportbasis(g,m)
    loc=loc.astype('f4')
    if sl=='idle':q[-1]=q[0];loc[-1]=loc[0]
    h,M=decode(g,q,loc);rest={n:M[:,i] for i,n in enumerate(g.names)}
    foot,pts,d,f,zone=feet(g,rest,loc)
    slip=norm(d[:,:,:2])*60
    code,start,end=NAMES.get(sl,('PFW',282.14,285.367))
    meta=dict(q=q,loc=loc,bone_names=np.array(g.names),fps=np.array(60),start_s=np.array(start,float),duration_s=np.array(end-start,float),
        source=np.array(code),source_time_s=a.source_time,source_angle_deg=np.array(a.shift),sole_cm=f.astype('f4'),foot_cm=foot.astype('f4'),
        sole_velocity_cm_s=slip.astype('f4'),sole_center_cm=(pts*zone[...,None]).sum(2).astype('f4'),loop=np.array(sl=='idle'))
    np.savez_compressed(out/(sl+'.npz'),**meta)
    loaded=(f[:-1]<.25)&(f[1:]<.25)
    log(f'{out.name}/{sl}.npz {len(q)} 帧，终点 {np.round(loc[-1],2)}，支撑滑移 p95/max {np.percentile(slip[loaded],[95,100]).round(2)}cm/s。')
if __name__=='__main__':
    out=HERE/sys.argv[1]
    out.mkdir(exist_ok=True)
    log(f'本机 Python PID {os.getpid()} {sys.argv}，每进程一线程。')
    for sl in sys.argv[2:] or contacts:save(sl,out)
    log('生成完成，下一步独立回读。')
