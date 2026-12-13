"""Check the skinned 3D pads for a separating plane. A negative margin flags validation by GJK."""
from scorehands import *
from scipy.spatial import cKDTree
def contours(p,s):
    a,cols,major=weights(p.who,s)
    skin=p.skin[:,:3,:].transpose(0,2,1)
    co=a@f32(skin.reshape(-1,3)[cols])
    pts=[co[major==i] for i in range(15)]
    return pts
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
def inspect(n,stride):
    z=dict(np.load(here/(n+'.npz')))
    bad={};near={};count=0;checks=0;cross=[]
    for i in range(0,len(z['q']),stride):
        sides=[(1,'')]
        if n=='catch':sides.append((-1,''))
        elif 'tq' in z:sides.append((-1,'t'))
        points=[]
        for s,key in sides:
            p=Pose(str(z['who']) if not key else 'T',z[key+'q'][i],z[key+'loc'][i])
            pts=contours(p,s);points.append(pts)
            count+=1
            for j in (2,5,8,11,14):
                for k in (1,2,4,5,7,8,10,11,13,14):
                    if k//3==j//3 or (k>j and k%3==2):continue
                    a,b=pts[j],pts[k]
                    if np.linalg.norm(a.mean(0)-b.mean(0))>4.3:continue
                    delta=test(a,b)
                    checks+=1
                    if delta<=0:
                        bad.setdefault(str((s,j,k)),[]).append(i)
            # DIPs on this rig approach the palm only after passing the MCP in wrist coordinates.
            h=9 if s==1 else 16
            axis=(p.skin[h,:3,:3]@p.r.axes[h])[:,1]
            reach=min(float((pts[j]-p.pt(h)) .dot(axis).min()) for j in (5,8,11,14))
            if reach<8.3:near.setdefault(str(s),[]).append(i)
        if n=='catch':
            a,b=points
            for j in (9,10,11,12,13,14):
                for k in (9,10,11,12,13,14):
                    if np.linalg.norm(a[j].mean(0)-b[k].mean(0))>4.3:continue
                    delta=test(a[j],b[k])
                    checks+=1
                    if delta<=0:bad.setdefault(str(('cross',j,k)),[]).append(i)
            cross.append(float(np.linalg.norm((p.pt(9)-p.pt(16)))))
    result=dict(hands=count,proximal_pairs=checks,distal_overlap={k:[min(v),max(v),len(v)] for k,v in bad.items()},folded_past_mcp=near,wrist_spacing_min_cm=min(cross) if cross else None)
    print(n,result,flush=True)
    log(f'{n} 三维指尖体积，{count} 手帧检验，{checks} 近邻包络对，{len(bad)} 组需复核。下一步继续。')
    return result
if __name__=='__main__':
    start()
    fn=sys.argv[1];stride=int(sys.argv[2])
    report={n:inspect(n,stride) for n in sys.argv[3:] or names}
    (here/(fn+'.json')).write_text(json.dumps(report,indent=2),encoding='utf8')
    log(fn+'.json 写入，CPU进程结束。下一步核异常。')
