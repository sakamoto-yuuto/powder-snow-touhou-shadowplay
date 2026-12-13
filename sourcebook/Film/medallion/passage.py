"""Medal exchange. All tracks are kept in world centimetres."""
from stage import *
from grip import fingers
from scipy.interpolate import CubicSpline
def M4(p,m):
    x=np.tile(np.eye(4),(len(p),1,1))
    x[:,:3,:3]=m;x[:,:3,3]=p
    return x
def trajectory(b,g):
    # Medal starts on the bow side, travels outside the elbow, then lies across
    # both palms. Lettering turns towards the audience in the insert.
    m=at([(412,18.,.8,52.4),(415.7,17.9,1.,53.6),(416.9,18.,1.,53.3),(419.4,17.7,1.,54.2),
        (420.29,19.6,.2,57.6),(425.9,17.7,1.,55.1),(426.26,16.6,10.5,55.85),
        (426.52,9.,19.9,56.4),(426.82,-3.3,22.4,55.7),(427.12,-16.7,16.,59.3),
        (427.54,-19.,3.6,70.),(427.98,-21.2,.1,78.7),(428.42,-20.4,0,80.8),(429.10,-20.3,-.6,80.),
        (429.48,-20.74,-.4,81.6),(429.85,-21.7,0,80.8),(430.44,-22.6,.4,74.4),
        (431.25,-25.9,0,69.56),(431.57,-26.5,0,69.65),(432.45,-26.7,.06,69.96),
        (433.17,-27,0,70.3),(433.77,-28.8,0,73.3),(434.17,-29.5,-.07,74.3),
        (434.42,-29.3,0,74.45),(434.85,-32.6,.43,76.8),(435.24,-36.3,.68,79.3),
        (435.72,-37.1,.7,81.59),(436.31,-36.8,.88,82.),(437.56,-35.5,1.06,81.7),
        (438.64,-34.8,1.5,79.7),(439.59,-34.4,1.36,78.2),(440.16,-34.8,1.,79.1),
        (440.63,-34.24,.7,77.6),(441.,-33.,.14,74.9),(441.25,-32.,-.14,68.2),
        (441.39,-30.,-.63,59.1),(441.66,-26.,-1.,45.)])
    m+=mix(g.loc,np.broadcast_to([26.,0,0],g.loc.shape),ease(426.,427.48))
    m[:,2]+=(.2*swing(.51)+.14*swing(1.27))*(1.-ease(430.56,431.5)+ease(433.2,433.72))
    tilt=curve(414,47,418,48,420.5,61,426,48,426.8,14,427.2,-32,427.9,-53,428.8,-52,429.56,-51,
             430.22,-39,431.42,-1.5,432.4,0,433.08,-.2,433.88,-19,434.27,-18,435.4,-20,437.66,-26,439.87,-33,440.35,-29,441.,-13,441.3,8,441.7,5)
    roll=curve(415,-5,419,1,426,1,426.86,-17,427.55,6,428.,0,429.,-3,430.,1,431.5,.5,432.4,-.7,433.64,-1.,434.5,.64,
               436,1.,438,3.,439,-2.,441.,1.,441.6,-7.)
    yaw=curve(415,-90,419,-93,420,-91,426,-89,426.8,-134,427.55,-99,428.,-87,429.78,-91,431.4,-90,433.3,-90,435,-86,438,-97,440,-91,441.6,-90)
    mR=rz(yaw)@rx(tilt)@ry(roll)
    return m,mR
def natural_fingers(r,s):
    base=[7.,0.,0.,4.,5.,6,7,8,12,6,9,10,14]
    return fingers(base,s)
def grip(b,g,p,R):
    fitted=read('medallion/grips.npz')
    for a in (g,b):
        isg=a is g
        for s,t in sides:
            G=np.diag([s,1,1])
            h='hand'+t
            offset=G@fitted[a.r+'p']
            rotation=G@fitted[a.r+'r']@G
            clasp=curve(427.,0,427.55,11,428.15,26.5,429.06,28.,429.55,25.6,430.36,10.,431.18,0.) if isg else curve(434.8,0.,436.,6.,438.7,4.,440.44,9.,440.85,3.,441.,0.)
            gripR=R@ry(-s*clasp)
            goal=p+mv(gripR,offset)
            axis=gripR@rotation
            if isg:
                active=(1-ease(434.54+.05*s,435.39+.09*s))
                outward=curve(406,11,426,14,427,18,428.2,11,429.6,14,431,15,433.2,16,434.68,16,435.3,14)
                pole=xyz(6.,-s*outward,-16.)
                if s>0:
                    # The left arm opens in advance while the right hand passes around the hip.
                    active*=1-ease(425.79,426.32)+ease(427.02,427.79)
                pull=ease(434.44+.05*s,435.4+.07*s)
                withdraw=ease(434.37+.022*s,434.70+.024*s)*(1-ease(434.70,435.24))
                goal+=xyz(7*pull+4.2*withdraw,-s*(6*pull+4.*withdraw),-8*pull+2.7*withdraw)
                axis=axis@rx(-18*pull)
            else:
                start=432.89-.079*s
                active=ease(start,433.84-.055*s)*(1-ease(440.88 if s<0 else 441.07,441.47 if s<0 else 441.55))
                goal+=xyz(-2.49,-0.,-5.)*(1-ease(start,433.9-.055*s))[:,None]
                pole=xyz(-12.,s*curve(433.7,6,434.3,4,436,8,438,6,441.,8),-17.)
            j=a.index['thumb.01'+t]
            grow=active.copy()
            if isg:grow*=1-.12*(1-ease(427.3,428.6))
            cur=blend(natural_fingers(a.r,s)[None,:,:,:].repeat(N,0),np.broadcast_to(fitted[a.r+t[1]],(N,15,3,3)),grow)
            a.q[:,j:j+15]=cur
            a.ik(s,goal,pole,axis,active)
            if not isg and s<0:
                # Change right-hand hold from edge to loop before the wind-up.
                take=ease(440.8,441.31)*(1-ease(441.31,441.58))
                target=at([(440.8,-9.,-11,71.),(441.06,-6.,-10.1,79.1),(441.23,-2.3,-8.8,80.6),(441.38,-1.5,-5.4,74.2),(441.57,-4.,-1.,65.)])
                q=aim(xyz(.92,.22,-.31),xyz(.13,1.,.33))
                a.ik(s,target,pole,q,take)
                close=ease(441.,441.46)*(1-ease(442.444,442.533))
                held=fingers([21.,1.,11.,22.,13.,43,59,66,68,48,54,53,51],s)
                a.q[:,j:j+15]=blend(a.q[:,j:j+15],np.broadcast_to(held,(N,15,3,3)),close)
        a.solve()
    left=b.w('upper_arm.L').copy()
    release=ease(441.29,441.50)*(1.-ease(441.59,441.95))
    b.target('upper_arm.L',rz(14.*release)@left)
    b.solve()
def knots(b):
    # A point just inside the web between the thumb and the index.
    return b.p('hand.R')+mv(b.w('hand.R'),np.array([.98,5.84,-.08]))
def fly(b,p,R):
    hand=knots(b)
    start=round((441.32-406)*60)
    release=round((442.533333333-406)*60)
    d=np.zeros_like(p);swingp=p.copy()
    # Damped pendulum integrated with moving anchors. The hand can throw the
    # string slack, never pull the disk farther than its full length.
    v=np.array([2.,0.,-49.])
    radius=23.95
    for i in range(start,N):
        dt=1/240
        pin=hand[i-1]
        now=swingp[i-1].copy()
        for j in range(4):
            pin=hand[i-1]+(hand[i]-hand[i-1])*(j+1)*.25
            prior=now.copy()
            v[2]-=981*dt
            now+=v*dt
            if i<=release:
                u=now-pin
                l=np.linalg.norm(u)
                if l>radius:now=pin+u*radius/l
            v=(now-prior)/dt*(.998 if i<=release else .9996)
        swingp[i]=now
        d[i]=unit(hand[i]-now) if i<=release else unit(rz(6)@ry(19)@d[i-1])
    u=ease(441.28,441.52)
    d[:start]=R[:start,:,2]
    d=unit(mix(R[:,:,2],d,u))
    cross=unit(np.cross(d,xyz(.95,.35,.05)))
    # Avoid accidental flips from the plate becoming edge-on.
    for i in range(start,N):
        cross[i]=unit(cross[i-1]-d[i]*np.dot(cross[i-1],d[i]))
    mR=np.stack((cross,np.cross(d,cross),d),axis=2)
    mR[:start]=R[:start]
    mR=blend(R,mR,u)
    return mix(p,swingp,u),mR
def cords(b,p,R):
    # 65 samples. Each half is a quadratic arc with a shared moving midpoint.
    hand=knots(b)
    release=round((442.533333333-406)*60)
    v=np.gradient(p,axis=0)*60
    anchor=p+mv(R,np.array([0.,.60,7.11]))
    acc=gaussian_filter1d(np.gradient(v,axis=0)*60,sigma=8,axis=0)
    drift=np.clip(-np.roll(acc,5,axis=0)*.024,-6.,6.)
    drift[:15]=0.
    tail=anchor+unit(xyz(3.6+1.3*swing(.77),1.25*swing(.82),-16.4)+drift)*16.72
    # The right hand catches the bottom of a hanging loop and raises it.
    tail+=xyz(.3*swing(.9),-4.2*ease(440.52,441.03),0.)
    hand[release+1:]=p[release+1:]+mv(R[release+1:],R[release].T@(hand[release]-p[release]))
    midpoint=mix(tail,hand,ease(440.79,441.07))
    u=np.linspace(0,1,33)[None,:,None]
    pieces=[]
    mounts=read('props/medal.npz')['loop_mounts']
    for s,mnt in zip([-1.,1.],mounts):
        begin=p+mv(R,mnt)
        delta=midpoint-begin
        wind=(.4*swing(2.15+s*.11)+.81*swing(.84+s*.08))
        outward=mv(R,xyz(s*(2.6+.3*wind),1.35+.4*wind,0.))
        outward+=xyz(s*1.58,.35,-3.8*ease(440.7,441.03)*(1.-ease(441.4,441.6)))
        axis=unit(delta)
        bow=unit(outward-axis*dot(outward,axis)[:,None])
        lo=np.zeros(N);hi=np.full(N,24.)
        for _ in range(14):
            width=(lo+hi)*.5
            control=.5*(midpoint+begin)+bow*width[:,None]
            part=(1-u)**2*begin[:,None]+2*(1-u)*u*control[:,None]+u**2*midpoint[:,None]
            short=norm(np.diff(part,axis=1)).sum(1)<18.34
            lo=np.where(short,width,lo);hi=np.where(short,hi,width)
        pieces.append(part)
    cord=np.concatenate((pieces[0],pieces[1][:,-2::-1]),axis=1)
    tangent=unit(np.gradient(cord,axis=1))
    normal=unit(np.cross(tangent,xyz(.068,1,.02)))
    row=cord[:,:,None,:]+normal[:,:,None,:]*np.array([-.46,.46])[None,None,:,None]
    tris=np.array([[i,i+2,i+1,i+1,i+2,i+3] for i in range(0,128,2)],'u4').reshape(-1,3)
    return cord,row.reshape(N,-1,3),tris
def place_soles_exact(q,loc,r):
    a=Rig(r)
    a.q=mat(q);a.loc=loc
    inv=np.linalg.inv(a.R[a.parent])
    a.rel=inv@a.R
    a.delta=mv(inv,a.H-a.H[a.parent])
    a.solve(20)
    d=read('summer/'+r+'.npz')
    h=[]
    for s,t in sides:
        i=list(d['mesh_names']).index(r+' · Slip-on · sole'+t)
        v=d['verts'][slice(*d['vert_offsets'][i:i+2])]
        j=a.index['foot'+t]
        height=(a.w('foot'+t)@np.linalg.inv(a.R[j]))[:,2,:]@(v-a.H[j]).T
        h.append(height.min(1)+a.pos[:,j,2])
    loc[:,2]-=np.minimum(*h)
    a.solve()
    return a
def build(outname):
    b=boy();g=girl()
    p,R=trajectory(b,g)
    grip(b,g,p,R)
    qb,qg=quat(b.q),quat(g.q)
    b1=place_soles_exact(qb,b.loc.astype("f"),"B")
    g1=place_soles_exact(qg,g.loc.astype("f"),"G")
    p+=mix(g1.loc-g.loc,b1.loc-b.loc,ease(433.7,434.57))
    b,g=b1,g1
    p,R=fly(b,p,R)
    cord,verts,tris=cords(b,p,R)
    medal=M4(p,R)
    out={'b':qb,'g':qg,'b_loc':b.loc.astype('f'),'g_loc':g.loc.astype('f'),
        'medal':medal.astype('f'),'cord':cord.astype('f'),'cord_verts':verts.astype('f'),'cord_tris':tris,
        'fps':60,'start_frame':24360,'release_frame':26552,'times':T}
    assert all(np.isfinite(a).all() for a in out.values())
    np.savez(home/outname,**out)
    for a in (b,g):
        for s,t in sides:
            wrist=norm(rotvec(a['hand'+t]))
            speeds=norm(rotvec(tr(a.q[:-1])@a.q[1:]))
            print(a.r,t,'wrist angles',wrist[[round((tm-406)*60) for tm in [413,427.,428.8,431.7,434.1,436,440.4,441.3,442.46]]].round(1))
            print('velocity peaks',[ (a.names[i],round(float(speeds[:,i].max()),1),round(T[speeds[:,i].argmax()],3)) for i in range(6,20) if speeds[:,i].max()>15])
    for t in [413,426.5,428.3,431.68,434.08,436.,441.5,442.43,442.533,442.55]:
        i=round((t-406)*60)
        print(t,'disc',p[i].round(1),'G',g.p('hand.R')[i].round(1),'B',b.p('hand.R')[i].round(1))
if __name__=='__main__':
    import sys
    build(sys.argv[1] if len(sys.argv)>1 else 'trial.npz')
