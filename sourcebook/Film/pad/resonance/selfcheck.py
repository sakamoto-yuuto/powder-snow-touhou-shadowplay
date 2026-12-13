from ward import *
from checkward import mesh,spans
import json
def furthest(a,b,axis):
    return a[np.argmax(a@axis)]-b[np.argmin(b@axis)]
def test(a,b):
    # Bounding spheres first, then GJK simplex in object space. Positive = proven apart.
    origin=a.mean(0)-b.mean(0)
    axis=unit(origin)
    dot=float((a@axis).min()-(b@axis).max())
    if dot>0:return dot
    x=furthest(a,b,-axis)
    simplex=[x];nxt=-x
    for _ in range(48):
        v=unit(nxt)
        p=furthest(a,b,v)
        sep=-float(p@v)
        if sep>1e-6:return sep
        if np.linalg.norm(nxt)<1e-7:return -1.
        simplex.insert(0,p)
        o=-p
        x=simplex[1]-p
        if len(simplex)==2:
            nxt=np.cross(np.cross(x,o),x)
            continue
        y=simplex[2]-p
        xyz=np.cross(x,y)
        if len(simplex)==3:
            if np.cross(xyz,y)@o>0:
                simplex.pop(1);nxt=np.cross(np.cross(y,o),y)
            elif np.cross(x,xyz)@o>0:
                simplex.pop(2);nxt=np.cross(np.cross(x,o),x)
            elif xyz@o>=0:nxt=xyz
            else:
                nxt=-xyz;simplex[1],simplex[2]=simplex[2],simplex[1]
            continue
        z=simplex[3]-p
        yz=np.cross(y,z);zx=np.cross(z,x)
        if xyz@o>0:simplex.pop(3);nxt=xyz
        elif yz@o>0:simplex.pop(1);nxt=yz
        elif zx@o>0:simplex.pop(2);nxt=zx
        else:return -1.
    return 0.

def inspect(q,stride=4,step=9):
    _,G=one(q)
    report={}
    for s,j in (('L',9),('R',16)):
        first=27 if s=='L' else 43
        times=np.unique(np.r_[np.arange(0,N,stride),np.arange(at(55.2),at(56.6)),np.arange(at(72.99),at(73.68))])
        fail={};near={};gap=100.;total=0
        local=np.linalg.inv(coord(G,j))[:,None]@G
        pairs=[(a,b) for a in (2,5,8,11,14) for b in range(15) if b//3!=a//3 and (a>b or b%3!=2)]
        for ii in np.array_split(times,1+len(times)//max(5,4*step)):
            x,idx=mesh('W.Hand.'+s,local[ii],step)
            pts=[x[:,idx==first+a] for a in range(15)]+[x[:,idx==j]]
            boxes=np.stack([(p.min(1),p.max(1)) for p in pts],axis=0)
            testpairs=pairs+[(a,15) for a in (5,8,11,14)]
            for a,b in testpairs:
                sep=np.maximum(boxes[a,0]-boxes[b,1],boxes[b,0]-boxes[a,1]).max(1)
                ids=np.nonzero(sep<.08)[0]
                for u in ids:
                    i=ii[u]
                    total+=1
                    g=test(pts[a][u],pts[b][u])
                    name=f'{a+first}-{b+first if b!=15 else j}'
                    if g<=0:fail.setdefault(name,[]).append(int(i))
                    elif g<gap:gap=g
        report[s]=dict(frames=len(times),checks=total,pairs=len(testpairs),flags={k:spans(np.isin(np.arange(N),v),t) for k,v in fail.items()},axis_bound_min=gap)
        print(s,report[s],flush=True)
        log(f'{s}手 {len(times)}帧，GJK 精算 {total} 对，未分离 {len(fail)} 组。下一步核对姿态。')
    return report
if __name__=='__main__':
    startlog()
    q=dict(np.load(here/'Q.npz'))
    out=inspect(q,*map(int,sys.argv[2:]))
    (here/(sys.argv[1]+'.json')).write_text(json.dumps(out,indent=2),encoding='utf8')
    log(f'{sys.argv[1]}.json 已完成，无遗留进程。下一步精调。')
