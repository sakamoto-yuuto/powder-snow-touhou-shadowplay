"""Check the entire reworked performance against the final clothing and prop meshes."""
from stride import *
from clearance import log
from grip import diskdist
from types import SimpleNamespace
import os, json
sys.path.insert(0,str(here.parent/'footlight'))
from check import parts,deform,cross

def surface(package,stride):
    q=dict(np.load(here/package))
    a=poseq(q,"G")
    rot=a.world@np.linalg.inv(a.R)
    h=a.pos-mv(rot,a.H)
    skin=np.ascontiguousarray(np.concatenate((rot,h[...,None]),axis=3),dtype='f4')
    dress=parts(lambda n:n.startswith(("Dress","Waist ribbon")))
    hands=[parts(lambda n:n.startswith("Hand."+s+".")) for s in "LR"]
    paper=read("props/medal.npz")
    # look/cast.token draws with hide=4. The static stand-in loop (part 2)
    # is discarded by hard.vert. Only the dynamic ribbon is used in this shot.
    tri=paper["tris"][np.all(paper["part"][paper["tris"]]!=2,axis=1)]
    index,links=np.unique(tri,return_inverse=True)
    paper=dict(verts=paper["verts"][index],tris=links.reshape(-1,3))
    def obj(v,t):
        return SimpleNamespace(out=np.ascontiguousarray(v,'f4'),tris=np.ascontiguousarray(t,'u4'),lo=v.min(0),hi=v.max(0))
    during=((T<427.2)|((T>435.01)&(T<=438.2)))
    sample=((np.arange(N)%stride==0)|((T>=425.9)&(T<=427.18)))&during
    events={};d=[]
    for i in np.flatnonzero(sample):
        for g in (dress,*hands):deform(g,skin[i])
        m=q["medal"][i]
        medal=obj(paper["verts"]@m[:3,:3].T+m[:3,3],paper["tris"])
        strap=obj(q["cord_verts"][i],q["cord_tris"])
        left,right=hands
        checks=[("ribbon_clothes",strap,dress),("medal_clothes",medal,dress),
                ("right_clothes",right,dress),("left_clothes",left,dress),
                ("right_ribbon",right,strap),("left_ribbon",left,strap)]
        for k,p,v in checks:
            hits,_=cross(p,v)
            if hits:events.setdefault(k,[]).append((T[i],hits))
        if T[i]<427.2:
            r=(right.out-m[:3,3])@m[:3,:3]
            d.append((T[i],diskdist(r).min()))
    prefix=Path(package).stem+("-s"+str(stride) if stride>1 else "")
    path=here/(prefix+"-surfaces.json")
    a=np.array(d);i,j=a[:,1].argmin(),a[:,1].argmax()
    proof=dict(source=package,frames=int(sample.sum()),minimum_disk_gap_cm=a[i].tolist(),maximum_disk_gap_cm=a[j].tolist(),pairs=[k for k,*_ in checks],hits=events)
    path.write_text(json.dumps(proof,indent=2)+"\n",encoding="utf8")
    count={k:len(v) for k,v in events.items()}
    log(f"PID {os.getpid()} {path} 完成，{proof['frames']} 帧，手与盘边间隙 {a[i,1]:.4f} 至 {a[j,1]:.4f}cm。相交帧 {count}。")
    print(path,a[i],a[j],count)
    for k,v in events.items():
        print(k,len(v),v[0],v[-1],max(v,key=lambda e:e[1]))
    assert not events and -.10<a[i,1]<=a[j,1]<.095
if __name__=="__main__":
    log(f"本机 CPU PID {os.getpid()} {sys.executable} {' '.join(sys.argv)} 加载项目已有 contact.dll，全身网格与盘、绳核验，勿停。")
    surface(sys.argv[1],int(sys.argv[2]) if len(sys.argv)>2 else 1)
