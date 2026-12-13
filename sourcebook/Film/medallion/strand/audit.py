from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from bvh import *
exec((here/'cross.py').read_text(encoding='utf-8-sig'))
arms=boy.group(('Arms.L','Arms.R'),True)
clothes=boy.group(('Henley · soft','Shorts'))
def mapmed(a,A):
    p,f,ids=a
    return (p-A[:3,3])@A[:3,:3],f,ids
with (here/(tag+'-audit.csv')).open('w',newline='') as file:
    w=csv.writer(file)
    w.writerow(['i','left','right','armcloth','fingerL','hands','beltDisk','rhDisk','lhDisk','self','minDist','width','halfA','halfB','handCloth','beltArm'])
    for i in frames:
        boy.track(i)
        rh=R();lh=L()
        e=arms();g=clothes()
        p=z['cord_verts'][i];c=z['cord'][i]
        tri=z['cord_tris']
        t=tree(*rh[:2]);r=tree(p,tri)
        A=z['medal'][i]
        ins=((p-A[:3,3])@A[:3,:3])
        diskhits=[int(k//2) for j,k in disk.overlap(tree(ins,tri)) if 1<=k//2<=62]
        x=overlap(e,g) if 2117<=i<=2169 else 0
        fl=len(between(lh,27)) if 2117<=i<=2169 else 0
        near=min(abs(dist(t,np.vstack((c[22:43],p[44:86])))))
        if near>.005 and 2102<=i<=2192:
            pocket=(rh[0][:,None]-c[24:41])
            close=(np.sum(pocket*pocket,axis=2).min(1)<1.3)
            if np.any(close):near=min(near,min(r.find_nearest(point)[3] for point in rh[0][close]))
        si=sum(abs(j//2-k//2)>1 for j,k in r.overlap(r))//2
        lengths=np.linalg.norm(np.diff(c,axis=0),axis=1)
        width=np.linalg.norm(p[1::2]-p[::2],axis=1)
        row=[i,overlap(lh,(p,tri)),len(t.overlap(r)),x,fl,overlap(lh,rh),len(diskhits),paper(mapmed(rh,A)),paper(mapmed(lh,A)),si,round(near,4),round(min(width),4),round(sum(lengths[:32]),4),round(sum(lengths[32:]),4),overlap(lh,g),overlap(e,(p,tri))]
        w.writerow(row)
        if i%15==0:print(*row,flush=True)
        if diskhits:print('disk',i,min(diskhits),max(diskhits))
        file.flush()
