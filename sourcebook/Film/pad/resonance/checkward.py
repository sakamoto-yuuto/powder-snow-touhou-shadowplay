"""Report real hand positions in the prop and neck frames, including alpha-only frames."""
from ward import *
import json,hashlib
from scipy.ndimage import minimum_filter
def spans(sel,times):
    times=np.asarray(times)
    return np.stack((times[sel&~np.r_[False,sel[:-1]]],times[sel&~np.r_[sel[1:],False]]),axis=-1).round(4).tolist()
def mesh(name,G,step,cut=None):
    a,bi,major=cache(name)
    use=np.arange(0,len(major),step)
    if cut is not None:use=use[cut[use]]
    aa=np.ascontiguousarray(a[use])
    gg=np.ascontiguousarray(G[...,bi,:3,:].swapaxes(-1,-2).reshape(G.shape[:-3]+(-1,3)))
    return aa@gg,major[use]
def points_from(v):
    return np.stack((np.rint((v[...,2]-115)*6),np.rint((v[...,0]+17)*6)),axis=-1).astype(int)
def front(ps,lo=0):
    size=(160,205)
    surface=np.full(size,100.)
    points=points_from(ps)
    keep=(points[:,0]>=lo)&(points[:,0]<size[0])&(points[:,1]>=0)&(points[:,1]<size[1])
    np.minimum.at(surface,tuple(points[keep].T),ps[keep,1])
    return minimum_filter(surface,5)
def cover(pts,surface):
    coords=points_from(pts)
    idx=(coords[:,0]>=0)&(coords[:,0]<len(surface))&(coords[:,1]>=0)&(coords[:,1]<surface.shape[1])
    inside=np.full(len(pts),100.)
    inside[idx]=surface[tuple(coords[idx].T)]-pts[idx,1]
    return inside
def judge(Q,stride=3,dense=False):
    R,G=one(Q)
    jaw=Q['jaw'][start:end+1]
    F=np.arange(start,end+1)
    report={}
    for j in (9,16):
        c=coord(G,j)
        v=angle(axis(coord(G,j-1)),axis(c))
        a=Rot.from_matrix(R[:,j]).magnitude()*180/np.pi
        print(j,'wrist bend',round(v.max(),2),'at',round(t[v.argmax()],3),'total',round(a.max(),3))
        report['wrist'+str(j)]={'peak':float(v.max()),'peak_s':float(t[v.argmax()]),'writing':float(v[Q['drawing'][F]].max()),'full':float(a.max())}
    da=Rot.from_matrix((R[1:].swapaxes(-1,-2)@R[:-1]).reshape(-1,3,3)).magnitude().reshape(-1,58)*180/np.pi
    print('rotation rate',round(da.max(),3),'deg/frame',t[np.argmax(da)//58],np.argmax(da)%58)
    report['angle_step']=float(da.max())
    p=Q['paper'][F];b=Q['pen'][F];inv=np.linalg.inv(p);invpen=np.linalg.inv(b)
    held=(t>56.32)&(t<72.97)
    write=Q['drawing'][F]
    ref=np.linalg.inv(source['paper'][F])@source['pen'][F]
    for label,v in [('edge_cm',norm(xform(coord(G,9),edge)-xform(p,pinch))[held]),('barrel_cm',norm(xform(coord(G,16),nib_local)-points(b))[held]),('stroke_cm',norm(points(inv@b)-points(ref))[write])]:
        print(label,v.max())
        report[label]=float(v.max())
    show=Q['show_paper'][F]
    kk=np.where(show)[0][::stride]
    M=inv[:,None,:,:]@G
    for n in ['W.Hand.L','W.Hand.R','W.Skin','W.Cotton | Short open sleeves']:
        best=[]
        for ii in np.array_split(kk,max(1,len(kk)//(6 if dense else 63))):
            pts,bones=mesh(n,M[ii],1 if dense else 29)
            gaps=np.max(abs(pts)-np.array([W/2,.162,H/2]),axis=2)
            best.extend(gaps.min(1))
        v=np.asarray(best)
        print(n,'min sep',round(v.min(),3),'at',round(t[kk[v.argmin()]],3),'intrusion>.07 times',spans(v<-.07,t[kk])[:8])
        report[n]={'min':float(v.min()),'beyond_0.07':spans(v<-.07,t[kk])}
    tips=np.linspace(.25,14.03,78)
    bp=xform((inv@b)[:,None],np.stack([tips*0,tips*0,tips],-1))
    gap=np.max(abs(bp)-np.array([W/2,.162,H/2]),axis=2)-np.interp(tips,[0,.6,1.18,13.9],[0,.08,.36,.39])
    report['barrel_cross_page']=spans((gap.min(1)<-.05)&Q['show_pen'][F],t)
    print('barrel vs page',report['barrel_cross_page'])
    kk=np.where(Q['show_pen'][F])[0][::stride]
    track=[]
    for ii in np.array_split(kk,max(1,len(kk)//(8 if dense else 50))):
        pts,bones=mesh('W.Hand.R',(invpen[:,None,:,:]@G)[ii],1 if dense else 16)
        gaps=norm(pts[:,:,:2])-np.interp(pts[:,:,2],[0,.4,.7,1.18,2,2.04,9.66,10.,12.71,13.3,14.03],[.011,.079,.125,.36,.36,.372,.372,.4,.385,.405,.13])
        gaps=np.maximum(gaps,np.maximum(-pts[:,:,2],pts[:,:,2]-14.03))
        track.extend(np.stack([gaps[:,(bones>=j)&(bones<j+3)].min(1) for j in (43,46,49,52,55)],1))
    g=np.asarray(track)
    print('pen min by finger',g.min(0).round(3),'worst',t[kk[g.argmin(0)]].round(3),'beyond .05',spans(g.min(1)<-.05,t[kk])[:8])
    print('pen held max',g[held[kk]].max(0).round(3))
    report['pen_fingers']={'min':g.min(0).tolist(),'max_held':g[held[kk]].max(0).tolist(),'beyond_0.05':spans(g.min(1)<-.05,t[kk])}
    for times in ((37.2,55.81),(55.82,73.33),(73.34,85.66)):
        idxs=np.where((t>=times[0])&(t<times[1]))[0][::max(2,stride)]
        best=1000;tworst=0
        for ii in np.array_split(idxs,max(1,len(idxs)//43)):
            l,_=mesh('W.Hand.L',G[ii],76)
            r,_=mesh('W.Hand.R',G[ii],76)
            d=np.maximum(np.max(l.min(1)-r.max(1),axis=1),np.max(r.min(1)-l.max(1),axis=1))
            for v in np.where(d<best)[0]:
                gap=cKDTree(l[v]).query(r[v])[0].min()
                if gap<best:best=gap;tworst=t[ii[v]]
        print('hands',times,round(best,3),'at',round(tworst,3))
        report['hands'+str(times[0])]=[float(best),float(tworst)]
    report['contact']=neck(Q,G,stride)
    return report
def neck(Q,G,stride):
    idxs=np.where(t>=86.6)[0][::max(1,stride)]
    result=[]
    basis=np.linalg.inv(G[:,4])[:,None]@G
    skin='W.Skin'
    A,bi,major=cache(skin)
    keep=(major<=6)
    for ii in np.array_split(idxs,max(1,len(idxs)//12)):
        geo=basis[ii]
        hand,bones=mesh('W.Hand.L',geo,8)
        gauze,_=mesh('W.Bandage | Gauze',geo,1)
        torso,_=mesh('W.Skin',geo,3,keep)
        knit,_=mesh('W.Cotton | Crew binding',geo,4)
        for k,i in enumerate(ii):
            h=hand[k]
            b=gauze[k]
            body_dist=cover(h,front(np.vstack((torso[k],knit[k]))))
            wrap=cover(h,front(b))
            tree=cKDTree(b)
            dd=tree.query(h[(bones>=31)&(bones<=32)])[0].min()
            result.append([t[i],body_dist.min(),bones[body_dist.argmin()],wrap.min(),bones[wrap.argmin()],dd])
    a=np.array(result)
    print('throat sample',a[::max(1,len(a)//9)].round(3).tolist())
    print('worst overlap torso',a[a[:,1].argmin()].round(3),'gauze',a[a[:,3].argmin()].round(3))
    return a.round(5).tolist()
if __name__=='__main__':
    startlog()
    n=sys.argv[1]
    Q=source if n=='source' else dict(np.load(here/'Q.npz'))
    report=judge(Q,int(sys.argv[2]) if len(sys.argv)>2 else 4,'dense' in sys.argv)
    report['sha256']=hashlib.sha256(((here.parent if n=='source' else here)/'Q.npz').read_bytes()).hexdigest()
    (here/(n+'.json')).write_text(json.dumps(report,indent=2),encoding='utf8')
    log(f'{n}.json 动作和碰撞检测结束，无常驻。下一步复查异常。')
