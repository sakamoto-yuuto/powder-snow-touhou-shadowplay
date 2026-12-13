from common import *
from scipy.spatial import cKDTree,ConvexHull
import time
def check(out,sl):
    p=Study(sl,out)
    free={'intro':[],'idle':[],'lane':[1],'snow':[1,-1],'shadowt':[-1]}[sl]
    fingers=[];minimum=100.;nearest=-1;hit=[]
    for j in range(len(p.h)):
        v=p.vertices(j)
        a=v-p.h[j,2];right=p.m[j,2]@X;forward=p.m[j,2]@Y;up=p.m[j,2]@Z
        screen=np.column_stack([158.+5.4*(a@right),115.-5.4*(a@up),250.+a@forward])
        z,l=depth(screen,316,230)
        count=0
        if 1 not in free:count+=np.count_nonzero((l>=165)&(l<=169))
        if -1 not in free:count+=np.count_nonzero((l>=171)&(l<=175))
        fingers.append(int(count))
        for side in free:
            s='.L' if side==1 else '.R';i=164 if side==1 else 170
            lo,hi=MESH['vert_offsets'][[i,i+6]]
            verts=v[lo:hi]
            thigh=v[subset('Pleated trousers'+s)]
            values=cKDTree(thigh[thigh[:,2]>55.]).query(verts,k=1)[0]
            mn=values.min()
            if mn<minimum:minimum=mn;nearest=j
            if mn<.27:hit.append([j,side,round(mn,3)])
    result=dict(samples=len(p.h),pocket_visible_max=int(max(fingers)),pocket_frames=int(np.count_nonzero(fingers)),max_frame=int(np.argmax(fingers)),
               near_cm=float(minimum) if free else None,closest_frame=nearest,close_samples=hit)
    log(f'{sl} {out.name} 兜内指尖可见 {result["pocket_frames"]} 帧，最大 {max(fingers)} 像素，最近裤腿 {round(minimum,3)}cm 近距 {len(hit)} 帧。')
    return result
if __name__=='__main__':
    out=HERE/sys.argv[1];log(f'PID {os.getpid()} python {sys.argv}。CPU 单线程逐帧核查。')
    stats={sl:check(out,sl) for sl in (sys.argv[2:] or ['intro','lane','snow','shadowt','idle'])}
    (out/'pocket.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2))
