"""World-space ankle choreography, two-bone legs and heel/toe roll. Z up in cm."""
import sys
from pathlib import Path
here = Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from passage import *
from audit import poseq,meshindex

old=read('medallion/Q.npz')
def smooth(x,sig=1.5):
    return gaussian_filter1d(x,sig,axis=0,mode='nearest')
def tab(key):
    return at(key).T
def pulse(start,top,end):
    return ease(start,top)*(1-ease(top,end))

# (lifts, lands, ankle x/y, facing, clearance in cm, toe off angle)
# Facing follows the girl's gaze from -X to -Y to +X on the departure.
G_LEFT=((234.,.5,178.),[
    (409.84,410.44,221.,1.8,179.,2.5,9),
    (413.10,413.57,198.,3.3,181.,3.5,15),
    (414.31,414.79,149.,5.2,182.,4.4,23),
    (415.59,416.06,103.,3.4,184.,4.,22),
    (416.86,417.31,58.5,-.4,188.,4.8,21),
    (418.05,418.56,24.,-5.3,181.,3.6,18),
    (435.39,435.76,21.,-15.2,244.,3.1,13),
    (436.105,436.41,49.,-22.,357.,5.2,21),
    (436.80,437.10,125.,-10.4,368.,6.1,29),
    (437.43,437.72,204.,.4,365.,6.4,31),
    (438.10,438.43,275.,11.8,367.,5.7,28),
    (438.84,439.22,307.,12.5,360.,3.1,15)])
G_RIGHT=((238.,12.,181.),[
    (412.39,412.92,215.,12.4,179.,2.9,16),
    (413.70,414.17,174.,14.6,179.,4.3,19),
    (414.93,415.44,124.,14.1,183.,4.4,23),
    (416.20,416.72,81.,11.,186.,4.2,21),
    (417.44,417.9,36.,7.,186.,4.3,21),
    (418.72,419.22,31.,5.7,183.,2.3,11),
    (435.83,436.08,27.,-30.,305.,4.6,18),
    (436.46,436.77,84.,-27.,363.,5.9,27),
    (437.12,437.42,164.,-15.,368.,6.2,30),
    (437.76,438.06,243.,-4.2,366.,6.1,28),
    (438.48,438.79,302.,.9,368.,4.3,21)])
B_LEFT=((-31.,6.1,-13.),[
   (412.38,412.88,-26.,7.9,2.,2.9,12.),
   (433.15,433.57,-20.,6.6,-1.,2.8,13.),
   (435.70,436.14,-27.,5.7,0.,2.,11.)])
B_RIGHT=((-24.7,-6.5,-21.),[
   (417.12,417.54,-33.55,-6.,-8.,2.6,13.),
   (439.78,440.15,-27.,-5.7,.0,2.4,11.)])
# Support transfers are distinct from foot swings. Lower the centre on loading,
# then vault over the planted leg before the other heel makes contact.
G_CENTRE=[
(406,234,6.9,-.9),(407.28,234.5,8.5,-1.3),(408.32,234,8.1,-.93),
(409.1,235.1,7,-1.7),(409.81,234.2,10.1,-1.45),(410.06,232,10.6,-.5),
(410.45,227.5,7.7,-1.8),(410.84,224.6,5.5,-1.7),(411.72,224.6,5.3,-1.2),
(412.39,222.7,3.9,-1.65),(412.61,221,3.6,-.36),(412.96,215,6.8,-1.47),
(413.28,210.8,10.7,-.38),(413.63,202.9,8.9,-1.62),(413.88,195.6,5.8,-.4),
(414.24,181.3,10.2,-2.25),(414.47,171,12.7,-.42),(414.85,156.7,10.,-2.28),
(415.11,146.9,7.1,-.52),(415.50,132.3,9.3,-2.24),(415.79,121,11.7,-.54),
(416.13,108.9,8.8,-2.1),(416.43,99.4,5.3,-.42),(416.79,86.6,6.1,-1.96),
(417.04,77.8,8.0,-.45),(417.36,65.5,4.8,-2.11),(417.62,55.4,1.9,-.41),
(417.97,43.,2.7,-1.95),(418.23,35.7,5.4,-.47),(418.63,28.6,.2,-1.74),
(418.99,25.6,-3.0,-.47),(419.29,26.3,-1.6,-1.27),(419.65,26.7,-.9,-.46),
(419.99,27.5,.1,-1.53),(420.4,28.3,.9,-2.26),(420.74,27.1,.2,-1.32),
(422.25,26.1,-1.3,-.87),(424.7,27.2,1.,-1.33),(425.79,27.5,2.4,-.82),
(426.35,28.4,2.2,-1.81),(426.89,27.2,-.9,-1.28),(427.56,26.9,-2.9,-.58),
(428.06,27.4,-1.2,-1.29),(428.72,27.6,.3,-.72),(429.3,27.1,-.4,-1.15),
(429.78,26.5,.9,-.65),(430.73,25.7,-1.5,-1.41),(431.38,25.4,-2.2,-.89),
(432.32,25.7,-1.6,-1.42),(432.83,25.9,-1.7,-1.),(433.89,25.,-2.2,-2.18),
(434.36,25.4,-1.2,-1.49),(434.87,27.3,1.4,-.51),(435.19,28.4,3.5,-1.36),
(435.46,28.2,3.25,-.79),(435.79,24.2,-8.8,-2.61),(435.95,23.7,-15.4,-.74),
(436.13,26.,-23.9,-2.43),(436.28,29.5,-26.7,-.74),(436.44,39.7,-25.1,-3.19),
(436.59,52.4,-23.6,-.76),(436.80,74.,-23.5,-3.51),(436.93,88.5,-21.9,-.59),
(437.13,112.6,-16.3,-3.78),(437.25,128.3,-13.5,-.68),(437.45,151.8,-12.3,-3.87),
(437.59,169.7,-11.2,-.60),(437.76,190.6,-6.2,-3.91),(437.91,208.,-2.8,-.67),
(438.10,229.7,-1.7,-3.82),(438.24,245.2,-.6,-.6),(438.47,264.3,5.3,-2.96),
(438.65,276.1,8.7,-.72),(438.85,291,6.5,-2.5),(439.07,299.2,3.8,-.86),
(439.3,303.,6.3,-1.67),(439.62,303.6,7.4,-.6)]
B_CENTRE=[
(406,-26.7,-1.7,-1.4),(407.13,-27.5,-2.4,-.93),(409.19,-27.,-.4,-1.71),
(410.73,-27.2,-1.9,-1.52),(411.4,-27.7,-2.9,-2.17),(411.96,-26.4,-3.3,-1.06),
(412.36,-25.9,-4.1,-1.75),(412.63,-25.6,-3.7,-.51),(412.96,-25.,1.,-1.67),
(413.59,-25.8,3.2,-.71),(414.83,-25.1,2.7,-.86),(416.49,-25.6,2.,-.65),
(417.19,-25.4,4.8,-1.46),(417.39,-25.3,4.6,-.65),(417.68,-27.2,.5,-1.12),
(418.74,-28.6,-1.7,-.72),(419.55,-28.65,-2.4,-.68),(420.37,-28.2,-1.5,-1.12),
(421.12,-28.4,-.9,-.86),(425.72,-26.9,2.1,-.89),(427.64,-27.8,.8,-1.3),
(428.39,-28.6,-1.9,-2.1),(429.81,-27.6,-2.6,-.98),(431.65,-27.2,-1.6,-.76),
(432.79,-27.6,-2.5,-1.53),(433.07,-28.,-3.3,-1.83),(433.34,-27.5,-3.3,-.61),
(433.65,-25.5,.35,-1.96),(434.07,-23.8,2.1,-2.47),(434.55,-24.8,1.,-1.48),
(435.18,-26.7,-1.9,-.79),(435.75,-29.9,-3.3,-.45),(436.19,-29.4,-.1,-.85),
(436.62,-27.,1.1,-.69),(437.52,-26.3,-.35,-.99),(438.48,-27.,1.7,-1.72),
(439.35,-27.7,2.8,-.89),(439.88,-26.9,3.8,-.57),(440.21,-26.4,.5,-1.7),
(440.53,-26.1,-.5,-.77),(440.92,-26.1,-1.,-1.43),(441.25,-26,1.3,-3.5),
(441.60,-26,4.3,-3.8),(441.9,-32,5.4,-3.8)]

def ankle(a,side,blocks):
    s,suf=side
    initial,steps=blocks
    k=a.index['foot'+suf]
    d=read('summer/'+a.r+'.npz')
    v=d['verts'][meshindex(a.r,'Slip-on · sole'+suf,d)].astype(float)-a.H[k]
    x,y,yaw=np.broadcast_to(np.array(initial,float)[:,None],(3,N)).copy()
    lift=np.zeros(N); pitch=np.zeros(N); phase=np.zeros(N)
    for start,end,x1,y1,alpha,height,off in steps:
        dt=end-start
        span=np.clip((T-start)/dt,0.,1.)
        quick=float(dt<.345 and off>=26)
        pre=.155 if quick else min(.135,.32*dt)
        off*=1.+quick*.13
        wt=ease(start-.012,end+.022)
        turn=ease(start-.01,end-.01)
        pitch+=curve(start-pre,0,start,off*(.63+.16*quick),start+dt*.22,off,start+dt*.78,-off*.34,end,-off*.24,end+.082,0)
        lift+=curve(start,0,start+dt*.36,height,start+dt*.7,height*.50,end,0)
        x+=wt*(x1-x[-1]); y+=wt*(y1-y[-1]);yaw+=turn*(alpha-yaw[-1])
        phase+=pulse(start-.03,start+dt*.51,end+.04)
    # Roll about the actual sole. Its pressure centre is fixed by integration,
    # including during double support and a toe-to-heel change of pivot.
    A=rz(yaw+90)@rx(pitch)
    z=(v@A[:,2,:].T).min(0)
    ank=xyz(x,y,lift-z)
    low=np.zeros((N-1,2))
    for beg in range(0,N-1,120):
        stop=min(N,beg+121)
        p=v@tr(A[beg:stop])+ank[beg:stop,None,:]
        h=(p[1:,:,2]+p[:-1,:,2])*.5
        w=np.exp((h.min(1)[:,None]-h)/.14)
        low[beg:stop-1]=(np.diff(p[:,:,:2],axis=0)*w[:,:,None]).sum(1)/w.sum(1)[:,None]
    events=np.flatnonzero(np.diff(np.r_[0,lift<.45,0])).reshape(-1,2)
    shift=np.zeros((N,2))
    for i,(first,last) in enumerate(events):
        st=np.cumsum(np.vstack([np.zeros(2),-low[first:last-1]]),0)
        st-=st[np.argmin(np.abs(pitch[first:last]))]
        shift[first:last]=st
        if i:
            old_end=events[i-1,1]-1
            ix=np.arange(old_end,first+1)
            shift[ix]=mix(shift[old_end],shift[first],ease(old_end,first,ix))
    ank[:,:2]+=shift
    return ank,A@a.R[k],yaw,phase

def legs(a):
    g=a.r=='G'
    a['root']=rz(-90 if g else 90)
    a.loc=smooth(at(G_CENTRE if g else B_CENTRE),1.32)
    steps=(G_LEFT,G_RIGHT) if g else (B_LEFT,B_RIGHT)
    foot=[ankle(a,side,blocks) for side,blocks in zip(sides,steps)]
    # Differential advance, with heel contact driving the hip. Reverse the
    # shoulder swing later at the chest to keep gaze and the medal quiet.
    delta=foot[0][0]-foot[1][0]
    if g:
        pir=curve(435.16,0,435.47,16,435.75,59,436.07,116,436.36,167,436.58,184,437.3,188,438.9,184)
        follow=curve(406,1,409,-1,412,-3,414,0,416,3,417.5,7,418.83,2,420,-2,426,3,426.65,-10,427.36,-4,429,0,434,3,435,-3,435.4,1)
    else:
        pir=np.zeros(N)
        follow=curve(406,-15,411.3,-19,412.75,-1,414,2,417.5,-4,421,-2,427,1,429,-4,431,-2,434,3,435.4,-2,437.5,4,439,-3,441,0)
    yaw=pir+follow+(180 if g else 0)
    f=mv(rz(yaw),X)
    twist=smooth(-dot(f,delta)*.20,4)
    weight=foot[0][3]-foot[1][3]
    tilt=smooth(-weight*2.7,2.3)+.7*swing(.38)
    pitch=curve(406,2.2,411,3.6,413,1.4,418,3,419.1,1.2,420.38,6,426,1.4,429,2.3,434,4.8,435.4,1.9,436.35,6,437.5,5,438.6,2) if g else curve(406,4.1,411.3,6,413,1.,418,2,433,3.,434,5.,435.3,1,439,5,441.4,13)
    a['pelvis']=pose(pitch,pir+follow+twist,tilt)
    if not g:
        b=poseq(old,'B')
        w=ease(441.04,441.54)
        a['pelvis']=blend(a['pelvis'],b['pelvis'],w)
        a.loc=mix(a.loc,b.loc,w)
        a.loc[:,2]-=curve(441.14,0,441.61,2.5,441.92,4.4,442.2,2.4,442.4,1.5,442.52,0)
        for k,(s,t) in enumerate(sides):
            p,M,y,ph=foot[k]
            # Original capture drives the long right step and toe spin.
            p[:]=mix(p,b.p('foot'+t),ease(440.65,440.97))
            M[:]=blend(M,b.w('foot'+t),ease(440.65,440.97))
    a.solve(20)
    need=np.zeros(N)
    for (s,t),(p,M,y,ph) in zip(sides,foot):
        hip=a.p('thigh'+t)
        L=sum(a.length[a.index[n+t]] for n in ('thigh','shin'))
        ceiling=np.sqrt(np.maximum(.1,(L-.32)**2-norm((p-hip)[:,:2])**2))
        need=np.maximum(need,hip[:,2]-p[:,2]-ceiling)
    # Smooth lower envelope avoids a sudden knee lock at the limit.
    from scipy.ndimage import maximum_filter1d
    a.loc[:,2]-=np.maximum(need,smooth(maximum_filter1d(need,5),1.58))
    a.solve(20)
    for (s,t),(p,M,y,ph) in zip(sides,foot):
        A,B,C=[n+t for n in ('thigh','shin','foot')]
        hip=a.p(A)
        la,lb=[a.length[a.index[n]] for n in (A,B)]
        d=norm(p-hip)
        along=(d*d+la*la-lb*lb)/(2*d)
        direction=unit(p-hip)
        # Knee follows toe direction plus an anticipatory contribution from hips.
        heading=y*.7+(yaw+twist)*.3+s*4
        pole=mv(rz(heading),X)
        if not g:
            h,k,z=[b.p(n) for n in (A,B,C)]
            axis=unit(z-h)
            ref=unit(k-h-axis*dot(k-h,axis)[:,None])
            pole=mix(pole,unit(smooth(ref,1.9)),ease(440.72,441.22))
        knee=unit(pole-direction*dot(pole,direction)[:,None])
        joint=hip+direction*along[:,None]+knee*np.sqrt(np.maximum(0,la*la-along*along))[:,None]
        pivot=unit(np.cross(knee,direction))
        a.target(A,aim(joint-hip,pivot))
        a.target(B,aim(p-joint,pivot))
        a.target(C,M)
        print(a.r,t,'leg residual',norm(a.p(C)-p).max().round(5),'min vertical',a.loc[:,2].min().round(2),'sink',need.max().round(2),T[need.argmax()])
    a.solve(20)
    a.twist=twist;a.weight=weight;a.tilt=tilt;a.pir=pir
    a.swingdot=smooth(dot(delta,f),2.2)

if __name__=='__main__':
    from audit import contacts
    for r in 'BG':
        a=Rig(r); legs(a)
        print(contacts(a))
        for j in [10,11,12,17,18,19]:
            speed=norm(rotvec(tr(a.q[:-1,j])@a.q[1:,j]))
            print(a.names[j],round(speed.max(),2),round(T[speed.argmax()],2))
