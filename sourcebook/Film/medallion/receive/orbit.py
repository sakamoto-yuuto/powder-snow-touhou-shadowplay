"""Test the feasible arc around the lower half, wrist- and elbow-limited."""
from calibrate import *
a=rig()
fit=np.load(here/'fit.npz');x=fit['x'];R=fit['R']
def evaluate(s,t,deg,time):
    i=index(time)
    h,e,w=[a.p(n+t)[i] for n in ('upper_arm','forearm','hand')]
    ref=np.diag([s,1.,1.]);F=M[i]@ref@ry(deg)
    goal=pin[i]+F@x[:3];W=F@R@ref
    axis=unit(goal-h)
    best=[]
    for v in np.linspace(0.,1.,11):
        pole=unit(-W[:,1])*v+unit(np.array([-6,s*9,-14]))*(1-v)
        pole=unit(pole-axis*dot(pole,axis))
        d=norm(goal-h);u,l=a.length[7],a.length[8]
        m=(d*d+u*u-l*l)/(2*d)
        mid=h+axis*m+np.sqrt(max(0.,u*u-m*m))*pole
        bend=np.degrees(np.arccos(np.clip(dot(unit(goal-mid),W[:,1]),-1.,1.)))
        fore=aim(goal-mid,np.cross(goal-mid,mid-h))
        offset=fore.T@W@a.rel[a.index['hand'+t]].T
        twist=np.degrees(np.arctan2(offset[0,2]-offset[2,0],offset[0,0]+offset[2,2]))
        best.append([bend+.10*norm(mid-e)+.55*max(0,abs(twist)-104.)+1.7*max(0,7-mid[1]*s),v,bend,twist,*mid])
    return np.array(min(best))
if __name__=='__main__':
    for s,t in sides:
        for tm in (433.85,434.4,435.2,437.,439.9,440.8):
            print(t,tm,'a v bend twist XYZ')
            for deg in (-8.,2.,10.,20.,30.,40.,50.):
                print(deg,evaluate(s,t,deg,tm).round(1))
    a=Fit();a.choose(np.arange(len(a.P)))
    for c in [-10,-5,0,10,20,30,40,50]:
        k=x.copy();k[13]=c;k[17]=c*1.2
        p,h,R=a.points(k);d=diskdist(p);g=a.G==3; j=np.where(g)[0][d[g].argmin()]
        print(c,d[j].round(3),p[j].round(2),p[g,1].max().round(2))
