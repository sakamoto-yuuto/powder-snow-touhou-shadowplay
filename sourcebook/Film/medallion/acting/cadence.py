"""Step/arm projection in the per-frame ground plane, and chest/head travel."""
from stride import *
def audit(name):
    q=read('medallion/acting/'+name)
    a=poseq(q,'G')
    f=-(a.w('pelvis')@a.R[1].T)[:,:,1].copy();f[:,2]=0;f=unit(f)
    x=dot(a.p('foot.L')-a.p('foot.R'),f)
    z=dot(a.p('hand.L')-a.p('hand.R'),f)
    l=dot(a.p('hand.L')-a.p('upper_arm.L'),f)
    r=dot(a.p('hand.R')-a.p('upper_arm.R'),f)
    knee=dot(a.p('shin.L')-a.p('shin.R'),f)
    h=a.p('head')-a.p('pelvis')
    b=a.p('chest')-a.p('pelvis')
    med=q['medal'][:,:3,3]-a.loc
    print(name)
    for lo,hi in [(413.6,416.76),(416.76,418.9),(435.41,436.45),(436.45,437.96)]:
        s=(T>=lo)&(T<=hi)
        print(lo,'ankle × relative wrist L/R, absolute diff', [np.corrcoef(x[s],y[s])[0,1].round(3) for y in [l,r,z]],'chest x range',np.ptp(b[s,0]).round(2),'head z variation',np.ptp(h[s,2]).round(2),'same strong',T[s&(x*z>0)&(abs(x)>9)&(abs(z)>10)].round(3))
    for i in np.flatnonzero(((T>=413.4)&(T<419.3))|((T>=435.36)&(T<437.9)))[::12]:
        print(round(T[i],3),'feet/knees/left/right/l-r',np.array([x[i],knee[i],l[i],r[i],z[i]]).round().astype(int),'chest-head',round(b[i,0],1),round(h[i,0],1))
    peak=norm(rotvec(tr(a.q[:-1])@a.q[1:]))
    print('peaks',[(str(a.names[i]),round(float(peak[:,i].max()),1),round(T[peak[:,i].argmax()],3)) for i in range(58) if peak[:,i].max()>7.])
if __name__=='__main__':
    for n in sys.argv[1:]:audit(n)
