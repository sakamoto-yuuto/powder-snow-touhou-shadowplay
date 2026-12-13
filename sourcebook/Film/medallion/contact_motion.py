"""Check motion-specific clearances between pairs of bare hands."""
from audit import *
def scan(file):
    q=read('medallion/'+file)
    windows=[(426.0,430.,'G'),(433.13,435.4,'BG'),(440.65,442.16,'B')]
    for begin,end,roles in windows:
        gaps=[];times=[];palmgap=[]
        for j in np.arange(round((begin-406)*60),round((end-406)*60)+1):
            hands=[]
            for r in roles:
                a=core.Pose(r,q[r.lower()][j],q[r.lower()+'_loc'][j])
                hands.extend([handcloud(a,t,44) for t in 'LR'])
            if len(hands)==4:
                A,B=np.vstack(hands[:2]),np.vstack(hands[2:])
            else:A,B=hands
            if norm(A.mean(0)-B.mean(0))>22:continue
            gap=cKDTree(A).query(B,distance_upper_bound=7)[0].min()
            gaps.append(gap);times.append(T[j])
            palmgap.append(norm(A.mean(0)-B.mean(0)))
        if not gaps:continue
        sm=np.flatnonzero(np.array(gaps)<.20)
        print(roles,'min gap',np.round(min(gaps),3),'t',times[np.argmin(gaps)],'near',np.round(np.array(times)[sm],3))
        j=round((times[np.argmin(gaps)]-406)*60)
        for r in roles:
            a=core.Pose(r,q[r.lower()][j],q[r.lower()+'_loc'][j])
            for name in ['hand.L','hand.R']:
                i=a.r.name.index(name)
                print(r,name,'wrist',a.pt(i).round(1),'palm',a.pt(i,a.r.tail[i]).round(1))
if __name__=='__main__':scan(sys.argv[1])
