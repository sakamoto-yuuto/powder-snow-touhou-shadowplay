"""Arm IK and staggered grip. Export only B arm channels to retain concurrent acting edits."""
from support import *
bones=np.r_[6:10,13:17,27:42,43:58]
def window(a,b,c,d,t=T):return ease(a,b,t)*(1-ease(c,d,t))
def make():
    package=dict(source)
    b=rig()
    X0=b.q.copy()
    fit=np.load(here/'hands.npz')
    for s,t in sides:
        x=fit['x'+t[1]]
        hand=fit['R'+t[1]]
        A='upper_arm'+t;E='forearm'+t;H='hand'+t
        start=432.86-.060*s;land=433.785-.064*s;seat=434.062-.058*s
        release=441.035 if s>0 else 440.655
        recover=441.285 if s>0 else 441.075
        # Angle in the plane of the disk. Lower hands share its weight, then slide outward.
        ang=curve(432.8,-7.,433.37,-4.,land,-.8,434.26,1.8,434.42,2.1,435.16,12.4,
                  435.9,9.1,437.07,6.3,438.32,9.6,439.54,7.1,440.11,12.7,440.69,9.4,441.2,3.3)
        ang+=s*curve(433.,.3,433.73,1.8,434.38,2.3,435.34,2.8,437.3,1.8,438.55,-1.9,440.56,2.4,441.1,0.)
        ref=np.diag([s,1.,1.])
        frame=M@ref@ry(ang)
        # Feed the fingers under the rim. The thumb still has air over the front.
        retreat=ease(release+.033,release+.179)
        clear=curve(start,13.6,land-.375,6.45,land-.15,1.92,land-.066,.68,land,0.)+5.6*retreat
        away=.31*window(start+.09,land-.185,land-.148,land)
        local=x[:3]+xyz(-.63*clear,away+.04*clear,-.83*clear)
        W=frame@hand@ref
        goal=pin+mv(frame,local)
        pole=unit(-W[:,:,1])*.57+unit(np.array([-6.,s*9.,-14.]))*.43
        # Let the upper arm bring the palm in. Lower-body balance stays in the source take.
        keep=window(start,land-.144,release+.112,recover)
        b.ik(s,goal,pole,W,keep)
        # Blend from the relaxed sleeve before the hand enters the close shot.
        # Pulling the forearm at an unreachable early target causes a straight-elbow snap.
        i=index(start); k=index(land-.09)
        for name in (A,E,H):
            j=b.index[name]
            active=np.arange(i,k)
            d=tr(b.q[i,j])@b.q[k,j]
            angle=rotvec(d)
            tail=rotvec(tr(b.q[k-1,j])@b.q[k+1,j])*.5
            lead=rotvec(tr(X0[i-1,j])@X0[i+1,j])*.5
            u=((active-i)/(k-i))[:,None]
            fade=u*u*(3.-2.*u)
            b.q[active,j]=b.q[i,j]@matrix(fade*angle+(u*(1.-u)**2*lead-u*u*(1.-u)*tail)*(k-i))
        b.solve(20)
        j=27 if s>0 else 43
        handq=ref@fingers2(x[6:])@ref
        poseq=np.broadcast_to(handq,(N,15,3,3)).copy()
        free=1.-window(land-.026,seat,release-.023,release+.096)
        poseq[:,0]=pose(-5.5*free,-3.1*s*free,19.3*s*free)@poseq[:,0]
        poseq[:,1]=poseq[:,1]@rx(-4.5*free)
        # Slightly different flexion in the free ring and little fingers.
        for k in (9,12):
            amt=(3.1 if k==9 else 4.2)*swing(.72 if k==9 else .84,k)
            amt+=curve(land-.17,-4.,land+.1,1.,434.38,1.,435.,4.,436.42,0.,440.6,1.)
            poseq[:,k+1]=poseq[:,k+1]@rx(amt)
            poseq[:,k+2]=poseq[:,k+2]@rx(.58*amt)
        for k in range(5):
            sl=slice(j+3*k,j+3*k+3); cc=slice(3*k,3*k+3)
            use=window(start+.17+.011*k,land-.166+.008*k,release+.115,recover)
            b.q[:,sl]=blend(X0[:,sl],poseq[:,cc],use)
        b.solve()
        active=(T>start)&(T<recover)
        held=(T>=land)&(T<release)
        reach=norm(b.p(A)-goal)
        elbow=np.degrees(np.arccos(np.clip(dot(unit(b.p(E)-b.p(A)),unit(b.p(H)-b.p(E))),-1,1)))
        print(t,'reach cm',reach[held].max(),'arm total',b.length[7]+b.length[8],
              'held wrist min/max',np.percentile(norm(rotvec(b[H]))[held],[0,100]),
              'elbow min/max',np.percentile(elbow[held],[0,100]))
        print('worst active wrist',norm(rotvec(b[H]))[active].max(),'error',norm(b.p(H)-goal)[held].max())
    q=quat(b.q);q0=source['b']
    q=np.where((dot(q,q0)<0)[...,None],-q,q)
    for s,t in sides:
        keep=(T>432.86-.060*s)&(T<(441.285 if s>0 else 441.075))
        affected=np.r_[7:10,27:42] if s>0 else np.r_[14:17,43:58]
        q[np.ix_(~keep,affected)]=q0[np.ix_(~keep,affected)]
    q[:,[6,13]]=q0[:,[6,13]]
    changed=np.flatnonzero(np.any(q[:,bones]!=q0[:,bones],axis=(1,2)))
    ix=np.ix_(changed,bones)
    package['b']=q0.copy();package['b'][ix]=q[ix]
    diff=norm(rotvec(tr(b.q[:-1])@b.q[1:]))
    for a,c in ((432.72,436.2),(436.2,440.56),(440.56,441.37)):
        test=np.where(((T[:-1]>=a)&(T[:-1]<c))[:,None],diff[:,bones],0.)
        row,col=np.unravel_index(test.argmax(),test.shape)
        print('peak',a,c,b.names[bones[col]],round(T[row],4),test.max())
    np.savez_compressed(here/'study.npz',**package)
    np.savez_compressed(here/'arms.npz',local=changed,frames=changed+int(source['start_frame']),
                       bones=bones,q=q[ix])
if __name__=='__main__':make()
