"""Read sampled world points, relative elbow rotations and hand shape for QA."""
from stride import *
from grip import diskdist
def trace(name,r,times):
    q=read('medallion/acting/'+name)
    a=poseq(q,r)
    print(r,name)
    for t in times:
        i=round((t-406)*60)
        M=q['medal'][i];p=M[:3,3]
        ref=np.zeros(3) if r=='B' else a.loc[i]
        print(f"{T[i]:.3f} P{(p-ref).round(1)}")
        for s,j in sides:
            xyzs=' '.join(str((a.p(k+j)[i]-ref).round(1)) for k in ['upper_arm','forearm','hand'])
            vs=' '.join(str(rotvec(a[k+j][i]).round().astype(int)) for k in ['upper_arm','forearm','hand'])
            palm=a.tip('hand'+j)[i]
            print(f'{j} {xyzs} ⇒{(palm-ref).round(1)} {vs} | {norm(rotvec(a["hand"+j][i])):.1f}')
if __name__=='__main__':
    for name in sys.argv[1:]:
        trace(name,'B',np.arange(432.93,434,.07))
        trace(name,'G',[406.,410.2,413.39,414.,414.9,415.51,416.4,418.22,419.88,420.39])
