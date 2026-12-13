"""Root, gaze, cloth response and grounded motion before the hands."""
from fk import *
from scipy.ndimage import gaussian_filter1d
def reorient(a,b):
    a=unit(a);b=unit(b)
    q=np.column_stack((np.cross(a,b),1+dot(a,b)))
    return Rot.from_quat(q).as_matrix()
def lock_support(b,delta,gap):
    # Integrate the residual only within planted intervals. Between intervals
    # return smoothly through the original swing. Targets pin the same sole point.
    targets=[];old=[];hinge=[];mid=[];footrot=[];sink=np.zeros(N)
    for i,(s,t) in enumerate(sides):
        p=(gap[1:,i]<.275)&(gap[:-1,i]<.275)
        runs=np.flatnonzero(np.diff(np.r_[0,p,0])).reshape(-1,2)
        w=np.zeros((N,2))
        for first,last in runs:
            off=np.cumsum(np.vstack((np.zeros(2),-delta[first:last,i])),axis=0)
            # Anchor long still holds at rest. For shorter holds minimise peak offsets.
            if first==0:off-=off[0]
            elif last==N-1:off-=off[-1]
            else:off-=.5*(off.min(0)+off.max(0))
            w[first:last+1]=off
        for (_,end),(start,_) in zip(runs[:-1],runs[1:]):
            ids=np.arange(end,start+1)
            alpha=ease(end,start,ids)
            w[ids]=mix(w[end],w[start],alpha)
        if len(runs):
            first=runs[0,0];last=runs[-1,1]
            w[:first]=w[first]*ease(first-9,first,np.arange(first))[:,None]
            w[last:]=w[last]*ease(last+9,last,np.arange(last,N))[:,None]
        h=b.p('thigh'+t).copy();k=b.p('shin'+t).copy();a=b.p('foot'+t).copy()
        g=a+np.c_[w,np.zeros(N)]
        old.append((h,k,a,b.w('thigh'+t).copy(),b.w('shin'+t).copy(),b.w('foot'+t).copy()))
        targets.append(g)
        l1,l2=b.length[[b.index['thigh'+t],b.index['shin'+t]]]
        reach=np.sqrt(np.maximum(.01,(l1+l2-.0001)**2-norm((g-h)[:,:2])**2))
        sink=np.maximum(sink,np.maximum(0,h[:,2]-g[:,2]-reach))
        print('support',b.r,t,'max ankle offset',round(norm(w).max(),3),'cm',flush=True)
    print('root correction z',sink.max())
    b.loc[:,2]-=sink
    b.solve(20)
    for i,(s,t) in enumerate(sides):
        h,k,a,ur,lr,fr=old[i]
        goal=targets[i];axis=unit(a-h)
        knee=unit(k-h-axis*dot(k-h,axis)[:,None])
        newh=b.p('thigh'+t)
        v=goal-newh;direction=unit(v)
        side=unit(knee-direction*dot(direction,knee)[:,None])
        la,lb=b.length[[b.index['thigh'+t],b.index['shin'+t]]]
        d=norm(v)
        along=(d*d+la*la-lb*lb)/(2*d)
        newk=newh+direction*along[:,None]+side*np.sqrt(np.maximum(0,la*la-along*along))[:,None]
        b.target('thigh'+t,reorient(k-h,newk-newh)@ur)
        b.target('shin'+t,reorient(a-k,goal-newk)@lr)
        b.target('foot'+t,fr)
        print('lock residual',norm(b.p('foot'+t)-goal).max())
def ground(b,stand):
    b.solve(20)
    d=read('summer/'+b.r+'.npz')
    feet=[]
    for s,t in sides:
        i=list(d['mesh_names']).index(b.r+' · Slip-on · sole'+t)
        v=d['verts'][slice(*d['vert_offsets'][i:i+2])].astype(float)
        j=b.index['foot'+t]
        A=b.w('foot'+t)@b.R[j].T;H=b.p('foot'+t)
        # All sole vertices define the vertical bound. Fix horizontal movement
        # at a material point near the centre of the current footprint.
        P=v-b.H[j]
        low=[];step=[]
        for start in range(0,N-1,120):
            end=min(start+121,N)
            p=P@tr(A[start:end])+H[start:end,None,:]
            z=p[:,:,2]
            low.append(z[:-1].min(axis=1))
            u=.5*(z[:-1]+z[1:]);w=np.exp((u.min(axis=1)[:,None]-u)/.14)
            step.append((w[:,:,None]*np.diff(p,axis=0)).sum(axis=1)/w.sum(axis=1)[:,None])
        feet.append((np.r_[np.concatenate(low),z[-1].min()],np.concatenate(step)))
    height=np.stack([p for p,_ in feet],1)
    dt=np.stack([p for _,p in feet],1)
    gap=height-height.min(1)[:,None]
    confidence=np.exp(-.5*(gap[1:]+gap[:-1])/.22)
    # During double support favour the steadier foot.
    confidence/=1+(norm(dt[:,:,:2])/.30)**2
    correction=-np.sum(dt*confidence[:,:,None],axis=1)/confidence.sum(axis=1)[:,None]
    centre=np.cumsum(np.vstack((np.zeros(3),correction)),axis=0)
    centre-=centre[np.searchsorted(T,430.)]
    error=norm(dt[:,:,:2]+correction[:,None,:2])*60.
    walking=(norm(np.diff(b.loc,axis=0))>.008)
    slip=error[(gap[1:]<.25)&(gap[:-1]<.25)&walking[:,None]]
    print(b.r,'horizontal correction',centre[0,:2].round(1),centre[-1,:2].round(1),'p95',np.percentile(slip,95) if slip.size else 0.)
    b.loc[:,:2]+=centre[:,:2]
    b.loc[:,2]-=height.min(axis=1)
    b.loc+=stand
    b.solve(20)
    lock_support(b,dt[:,:,:2]+correction[:,None,:2],gap)
def boy():
    b=Rig('B')
    b['root']=rz(90.)
    breath=swing(.32)
    b['spine']=pose(curve(406,6,411,8,413.5,3,417,0,420,2,426,0,431,6,434,9,435,1,436,0,438,4,439.7,7,441.5,8)+.61*breath,
                    curve(406,-12,411,-14,413.4,-6,419,0,434,0,437,4,440,-1),.9*swing(.23))
    b['chest']=pose(curve(406,3,410.95,6,412.86,1,417,-1,427,-1,430,0,434,5,435.3,-2,438,1,441,6)+.85*breath,
                    curve(406,-24,411,-29,413.29,-9,417,1,432,0,435,3,438,1,441,-3),1.5*swing(.19))
    yaw=curve(406,-34,410,-36,411,-32,411.9,-5,412.58,20,413.61,10,416,3,419,-1,428,2,432,0,435.5,3,436.45,-13,437.99,-6,439,0,441,-1)
    pitch=curve(406,23,410.61,25,411.32,18,412.67,1,413.52,-1,417,2,419,-2,426,1,428,-3,429.8,8,431.91,17,434,17,435,9,436,-.5,437,2,438.25,19,440.3,25,441.23,23)
    b['neck']=pose(.36*pitch,.34*yaw,-2.)
    b['head']=pose(.64*pitch+.76*swing(.45),.66*yaw+.8*swing(.29),curve(406,-5,412,-3,415,3,430,-1,434,0,436,2,439,-3))
    for s,t in sides:
        b['clav'+t]=pose(-1.+curve(432,0,433,3,434.1,7,436,3,440,5),0,s*curve(432,0,433.5,5,434.5,8,436,2))
        b['upper_arm'+t]=pose(3+2.5*s*breath,s*6,s*9)
        b['forearm'+t]=pose(-6-1.9*swing(.25),s*11,-s*2)
        b['hand'+t]=pose(-3,0,-s*4)
    duration=(T-441.50)*60
    rot,loc=clip('medal_memory',duration)
    mixbody=ease(440.98,441.52)
    b.q[:,1:20]=blend(b.q[:,1:20],rot[:,1:20],mixbody)
    b.loc=mv(rz(90),loc-loc[0])*.66
    ground(b,[-26.,0.,0.])
    return b
def girl():
    g=Rig('G')
    g['root']=rz(-90)
    breath=swing(.35,1.)
    arrive=curve(412.41,0,413.3,24,415.9,110,416.84,147,417.45,172,418.8,222,419.92,270,420.71,287)
    about=curve(435.18,150,435.55,169,435.98,207,436.58,272,437.86,408,438.35,426)
    a,ap=clip('arrive',arrive)
    c,cp=clip('about',about)
    intro=1-ease(419.13,420.72)
    ext=ease(435.18,435.73)
    g.q[:,1:20]=blend(g.q[:,1:20],a[:,1:20],intro)
    g.q[:,1:20]=blend(g.q[:,1:20],c[:,1:20],ext)
    g.loc=mv(rz(-90),ap-ap[-1]+(cp-cp[0])*ext[:,None])*.648
    # Slightly asymmetric approach and a quick glance over the near shoulder.
    g['spine']=g['spine']@pose(curve(413,0,415,2,417,3,419.51,1,420.47,9,424,5,426,1,429,0,432,4,434,7,435,0,435.6,1,436.2,0)+.35*breath)
    g['chest']=g['chest']@pose(curve(416,0,419,1,420.23,8,424,4,426.5,-1,428,1,429.63,-3,431,1,434,4,435,-2,436,0)+.53*breath,
                 curve(418,0,419,-2,426,-4,426.69,-11,427.36,-5,428.66,0,434,1,435,0,435.75,6,436.5,-3,437.7,0))
    yaw=curve(412,-5,414,4,416,-2,420,0,426,-2,427,-9,429,0,434,-3,435,-5,435.45,15,435.89,-30,436.24,-49,436.82,-12,437.3,0)
    pitch=curve(413,4,415,3,416.5,11,417,5,418,-2,419.38,7,420.45,-14,424,-10,426,5,427.53,14,428.49,0,429.45,-3,430.56,7,432.2,11,433.54,8,434.77,-2,435.35,4,436,5,437,0)
    g['neck']=g['neck']@pose(.35*pitch,.37*yaw)
    g['head']=g['head']@pose(.65*pitch+.54*swing(.4),.63*yaw,curve(414,0,417,-2,418,1,419,2,420.42,-5,426,-4,428,3,430,1,433,0,434.86,4,435.4,0,436,-3,437,0))
    for s,t in sides:
        g['clav'+t]=g['clav'+t]@pose(curve(415,-2,419,1,426,0,428.8,4,429.12,6,430.7,3,434,5,435,-1,436,0),0,s*curve(415,-3,426,-3,427,3,428,7,434,6,435,0))
        g['upper_arm'+t]=blend(pose(3,s*5,s*6),c[:,g.index['upper_arm'+t]],ext)
        g['forearm'+t]=blend(pose(-4,s*5,0),c[:,g.index['forearm'+t]],ext)
        g['hand'+t]=blend(pose(-3,0,-s*3),c[:,g.index['hand'+t]],ext)
    phase=(arrive-148)*2*np.pi/76+(about-150)*2*np.pi/71
    walk=(intro+ext)*.8
    g['skirt.01']=pose(2.6*np.sin(phase*2)*walk-1.8*ext,-3*np.sin(phase)*walk,2.1*walk*np.cos(phase))
    g['skirt.02']=pose(2.5*np.sin(phase*2-.8)*walk+curve(435,0,435.89,4,436.57,-2,437,1),-2*walk*np.sin(phase-.68),2.*walk*np.cos(phase-.84))
    for j in range(4):
        g[f'hair.0{j+1}']=pose(.48*np.sin(phase*2-.5*j)*walk+.44*breath,curve(435,0,435.76,-3,436.08,3,436.64,-1,437,0),.72*np.sin(phase-.4*j)*walk)
    ground(g,[26.,0.,0.])
    return g
if __name__=='__main__':
    b=boy();g=girl()
    for t in [406,413.3,416.8,418.,419.5,420.5,426,429.7,431,433.6,435.1,435.7,436.4,437.9,441.5,442.43]:
        i=round((t-406)*60)
        print(t,'g',g.loc[i].round(1),'head',g.p('head')[i].round(1),'B',b.loc[i].round(1),'head',b.p('head')[i].round(1))
