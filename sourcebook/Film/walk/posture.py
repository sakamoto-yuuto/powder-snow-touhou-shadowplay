"""Support transfer and look choreography for the adult control skeleton."""
from model import *
from scipy.ndimage import maximum_filter1d
def curve(t,rows):
    return release.signal(t,rows)
def key(t,rows):return curve(t,rows)[:,0]
def hands_on_coat(g,a,m,settings=(.30,3.26,2.95,-2.44,-.151)):
    openness,dx,dy,dz,frontal=settings
    # Place the wrists at the actual jacket welts, not at the ankles' hip offsets.
    # Compute a target from the same LBS weights and the current chest lean.
    C=blendrot(m['pelvis'],m['spine'],.73)
    T=m['chest']
    t=a.t
    for s,side in (('.L',1),('.R',-1)):
        up='upper_arm'+s;fore='forearm'+s;hand='hand'+s;clav='clav'+s
        # Keep a little of the captured shoulder counter-motion even when a hand is held.
        collar=cliprot(tr(a.r['chest'])@a.r[clav],6,.31)
        m[clav]=T@rz(side*4.)@ry(side*3.)@collar
        h=fk(g,m)
        # The weighted midpoint on the lip is a fixed contact marker.
        anchor=mouth(g,m,h,s)
        start=h[up]
        wrist=anchor+C@np.array([side*dx,dy,dz])
        axis=unit(wrist-start)
        length=norm(wrist-start)
        lu,lf=norm(g.d[up]),norm(g.d[fore])
        dist=(lu**2-lf**2+length**2)/(2*length)
        depth=np.sqrt(lu**2-dist**2)
        pole=C@np.array([side*openness,.94,-.06])
        # A small abducting motion follows shoulder rotation and breath.
        turn=np.arctan2((tr(C)@T)[:,1,0],(tr(C)@T)[:,0,0])
        pole+=((C@X)*np.clip(.14*turn,-.062,.062)[:,None])
        pole=unit(pole-axis*dot(pole,axis)[:,None])
        elbow=start+dist[:,None]*axis+depth[:,None]*pole
        du,df=unit(elbow-start),unit(wrist-elbow)
        hinge=unit(np.cross(g.d[up],g.d[fore]))
        normal=unit(np.cross(du,df))
        m[up]=frame(normal,du)@frame(hinge,g.d[up]).T
        fb=frame(normal,df)@frame(hinge,g.d[fore]).T
        ray=unit(g.d[hand]);across=unit(g.h['little.01'+s]-g.h['index.01'+s])
        palm=-side*unit(np.cross(ray,across))
        # The palm passes just under the jacket. Elbow and wrist share pronation.
        direction=C@unit(np.array([-side*.59,frontal,-.79]))
        toward=C@unit(np.array([-side*.42,.92,.01]))
        m[hand]=frame(toward,direction)@frame(palm,ray).T
        aligned=orient(m[hand]@unit(g.d[fore]),df)@m[hand]
        m[fore]=blendrot(fb,aligned,.86)
    return m
@lru_cache(None)
def markers(s):
    sl=subset('Pocket opening'+s)
    ids=MESH['ids'][sl]
    v=MESH['verts'][sl].astype(float)
    w=MESH['weights'][sl].astype(float)
    data={}
    for i in np.unique(ids):
        weights=(w*(ids==i)).sum(1)
        if weights.sum()>.001:data[int(i)]=(weights.mean(),np.average(v,axis=0,weights=weights))
    return data
def mouth(g,m,h,s):
    y=0.
    for i,(weight,point) in markers(s).items():
        b=g.names[i]
        y+=weight*(h[b]+m[b]@(point-g.h[b]))
    return y
def redraw(m,b,desired,w=1.):
    m[b]=blendrot(m[b],desired,w)
def shoulders(g,a,m):
    t=a.t;slug=a.slug
    if slug=='throw':return
    P=m['pelvis']
    indices=['pelvis','spine','chest','neck','head']
    raw=[Rot.from_matrix(m[k]).as_euler('xyz',degrees=True) for k in indices]
    if slug=='intro':
        # A tiny hesitation at the sound, then ear, gaze, coat and finally feet.
        ht=curve(t,[(0,-2,12,.5),(2.2,0,15,-1),(4.75,-1,13,.5),(5.38,.4,14,1.5),
          (6.15,3,11,3),(6.87,2,11,3.1),(7.37,4,11,1),(7.72,14,9,-5.5),
          (8.03,17,5,-5),(8.38,21,3,-3.5),(8.92,65,-2,2),(9.29,83,-4.2,1),
          (9.84,87,-5,0),(10.56,90,-5.8,-.5),(11.34,89,-5.1,-.6)])
        turn=key(t,[(0,0),(6.6,0),(7.45,.5),(7.93,3.),(8.33,6),(8.69,13),(9.24,49),(9.7,66),(10.24,68),(10.74,70),(11.34,69)])
        hip=key(t,[(0,0),(8.38,0),(8.82,4),(9.22,21),(9.64,42),(10.14,53),(10.5,55),(11.34,54)])
        erect=ramp(t,7.6,9.8)
        rotbase=raw[0][:,2].copy()
        m['pelvis']=rz(hip)@P
        chestYaw=turn+(raw[2][:,2]-3.2)*(.74-.45*erect)
        chestPitch=9.4-5*erect+(raw[2][:,0]-10.6)*.65
        chestBank=raw[2][:,1]*.75+key(t,[(0,0),(7.36,.3),(8.03,-2),(8.46,-.5),(8.96,2.3),(9.53,-1.2),(10.17,.2),(11.34,0)])
        ht+=np.column_stack([raw[4][:,2]-11,raw[4][:,0]-18,raw[4][:,1]-1.8])*(1-erect[:,None])*[.43,.38,.36]
    elif slug=='lane':
        ht=curve(t,[(0,1,8,-.5),(1.4,0,13,1),(2.6,-1,16,0),(3.2,-3,17,1.2),
          (4.1,-2,16,.2),(4.6,1,11,-.1),(5.25,3,8.8,-1),(5.9,3.3,8,-.2)])
        ht+=np.column_stack([raw[4][:,2]+3,raw[4][:,0]-19,raw[4][:,1]+2])*[.3,.4,.4]
        chestYaw=raw[2][:,2]*.67
        chestPitch=raw[2][:,0]*.64-2.
        chestBank=raw[2][:,1]*.82
    elif slug=='snow':
        ht=curve(t,[(0,5,4,0),(1.2,3,7,-1),(2.4,0,10,.5),(3.2,-1,8,.2),(4.86,-3,5,-1)])
        ht+=np.column_stack([raw[4][:,2]-11,raw[4][:,0]-15,raw[4][:,1]-2])*[.48,.60,.4]
        chestYaw=(raw[2][:,2]-3)*.93
        chestPitch=raw[2][:,0]*.78
        chestBank=raw[2][:,1]*.80
    elif slug=='idle':
        breath=-np.cos(t*np.pi*.4)
        ht=np.column_stack([-.5+.95*np.sin(t*np.pi*.4),14.3-.72*breath,-1.+.58*np.sin(t*np.pi*.4+.45)])
        ht+=np.column_stack([raw[4][:,2]-2,raw[4][:,0]-16,raw[4][:,1]-2])*[.47,.62,.55]
        chestYaw=raw[2][:,2]*.65
        chestPitch=raw[2][:,0]*.66-1.05*breath
        chestBank=raw[2][:,1]*.60
    chest=rz(chestYaw)@ry(chestBank)@rx(chestPitch)
    head=rz(ht[:,0])@ry(ht[:,2])@rx(ht[:,1])
    m['chest']=chest
    m['spine']=blendrot(m['pelvis'],chest,.58)
    m['neck']=blendrot(chest,head,.53)
    m['head']=head
    hands_on_coat(g,a,m)
def stridefix(g,a,m,loc,original):
    if a.slug=='throw':return
    N=len(loc);t=a.t
    foot,p,d,f,zone=original
    # Narrow crossing gaits were recorded without winter shoes.
    # Hold each loaded support in world space while widening the lower swing.
    amount={'intro':2.15,'lane':3.45,'snow':2.78,'idle':0}[a.slug]
    foot[:,0,0]+=amount;foot[:,1,0]-=amount
    if a.slug in ('intro','lane','snow'):
        from refine import contact,spacetime
        contact(g,a,m,loc,foot,f)
    if a.slug=='intro':
        # Weighted turn on two new footfalls. The body follows the eyes.
        k0=np.argmin(abs(t-8.35));a0=foot[k0].copy()
        center=a0.mean(0);dy=center[1]
        def advance(j,s,x,y,z,angle,begin,stop):
            u=np.clip((t-begin)/(stop-begin),0,1)
            weight=u*u*u*(10.-15.*u+6.*u*u)
            lift=np.sin(np.pi*u)**2
            stepped=weight[:,None]*(np.array([x,dy+y,g.h['foot'+s][2]])-foot[:,j])
            foot[:,j]+=stepped
            m['foot'+s]=blendrot(m['foot'+s],rz(angle),weight)
            m['foot'+s]=m['foot'+s]@rx(lift*9*np.cos(np.pi*u))
            h=(outsole(g,s)@tr(m['foot'+s]))[...,2].min(1)
            sel=u>0
            foot[sel,j,2]=-h[sel]+z*lift[sel]
            f[sel,j]=z*lift[sel]
            patch=foot[:,j,None,:]+outsole(g,s)@tr(m['foot'+s])
            movement,_,_=support.steps(patch[:,None,:,:])
            ww=ramp(t[1:],8.35,8.56)*ramp(np.maximum(f[:-1,j],f[1:,j]),.97,.24)
            foot[:,j,:2]+=support.minimize_slip(movement[:,0,:2],ww*12.,14)
        advance(0,'.L',12.,8.6,4.5,62.,8.82,9.47)
        advance(1,'.R',-5.,-9.3,3.65,58.,9.62,10.22)
        loc[:,0]+=key(t,[(0,0),(8.40,0),(8.82,-3.0),(9.03,-4.5),(9.30,-1.2),(9.69,9.4),(9.91,12.3),(10.35,11.6),(10.8,10.7),(11.34,10.85)])
        loc[:,1]+=key(t,[(0,0),(8.36,0),(8.9,2.1),(9.25,3.35),(9.8,6.1),(10.06,5.5),(10.42,3.1),(11.34,3.55)])
        loc[:,2]+=key(t,[(0,0),(8.46,0),(8.87,-1.2),(9.22,-.1),(9.50,-1.65),(9.61,-1.2),(9.89,.15),(10.22,-1.1),(10.44,-.5),(11.34,0)])
    if a.slug=='idle':
        loc[:,0]+=.53*np.sin(t*.4*np.pi)
        loc[:,2]+=.12*np.sin(t*.4*np.pi-.41)-.19
    if a.slug in ('intro','lane','snow'):
        spacetime(g,a,m,loc,foot,f)
    h=fk(g,m)
    need=np.zeros(N)
    for j,s in enumerate(['.L','.R']):
        dx=foot[:,j]-loc-h['thigh'+s]
        leg=norm(g.d['thigh'+s])+norm(g.d['shin'+s])-.10
        ext=np.sqrt(np.maximum(0,leg*leg-norm(dx[:,:2])**2))
        need=np.maximum(need,-dx[:,2]-ext)
    loc[:,2]-=np.maximum(need,smooth(maximum_filter1d(need,5),2.1))
    for j,s in enumerate(['.L','.R']):
        support.ik(g,m,s,loc,foot[:,j],np.ones(N))
    loc[:,:2]-=loc[0,:2].copy()
def adapt(slug):
    g,a,m,loc=base(slug)
    original=feet(g,m,loc)
    shoulders(g,a,m)
    stridefix(g,a,m,loc,original)
    return g,a,m,loc
def check(slug):
    g,a,m,loc=adapt(slug)
    p,pts,d,f,zone=feet(g,m,loc)
    h=fk(g,m)
    for n in ['head','chest','pelvis']:
        print(n,yaw(m[n])[[0,-1]].round(1),end=' ')
    print('ground',np.round([f.min(),f.min(1).max()],4),'slip25',np.percentile(norm(d[:,:,:2])[(f[1:]<.25)&(f[:-1]<.25)]*60,[50,95,100]).round(2))
    for s in ('.L','.R'):
        v=Rot.from_matrix(tr(m['forearm'+s])@m['hand'+s]).magnitude()*180/np.pi
        elbow=mv(tr(m['chest']),h['forearm'+s]-h['upper_arm'+s])
        print(s,'wrist',np.round(np.percentile(v,[0,50,100]),1),'elbowrange',np.round(np.percentile(elbow,[10,90],axis=0),1),'forearm angle',np.round(np.percentile(Rot.from_matrix(tr(m['upper_arm'+s])@m['forearm'+s]).magnitude()*180/np.pi,[50,100])))
    if slug=='intro':
        print('heel',f[310:319,0].round(2),'gaze',yaw(m['head'])[440::32].round(0),'end',loc[-1].round(1))
if __name__=='__main__':
    note(f'PID {os.getpid()} python posture.py > posture.log')
    for name in NAMES:print(name);check(name)
    note('五段接触、腕屈和后跟检查已输出至 posture.log。')
