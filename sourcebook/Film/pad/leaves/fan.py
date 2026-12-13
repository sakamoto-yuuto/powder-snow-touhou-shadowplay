"""Air catching a sheet when Rina snaps the pad back towards her body.
Two preshow cuts carry on into a macro of the pen finishing the next word.
Resample the already validated retraction at the correct shoulder origin.
"""
from quarto import *
from scipy.spatial.transform import Slerp

def source_dance(old,params,turn):
    r,G=one(old)
    ranges=[]
    for a,b,lo,hi in params:
        take=np.arange(a,b)
        rtime=(take-a)/(b-a-1)
        # A little anticipation, followed by the whip. No deceleration into the cut.
        sample=lo+(hi-lo)*(rtime-.079*np.sin(rtime*np.pi))
        ranges.append((take,sample))
    left=coord(G,9);right=coord(G,16)
    joints=[left.copy(),right.copy()]
    targets=[]
    for (j,goal) in zip([9,16],joints):
        sh=points(coord(G,j-2))
        for idx,(k,s) in enumerate(ranges):
            n=k-start;orig=points(goal)[n].copy()
            src=np.arange(int(s.min())-1,int(s.max())+2)
            A=src-start
            pos=PchipInterpolator(src,points(goal)[A]-sh[A],axis=0)(s)
            rr=Slerp(src,SO.from_matrix(rot(goal)[A]))(s)
            weight=bcurve(k,k[0],k[0]+(14 if idx==0 else 11))
            delta=(rr*SO.from_matrix(rot(goal)[n]).inv()).as_rotvec()*weight[:,None]
            goal[n,:3,:3]=SO.from_rotvec(delta).as_matrix()@rot(goal)[n]
            goal[n,:3,3]=orig+weight[:,None]*(pos+sh[n]-orig)
            if j==9:
                # Jolt bottom of the pad towards her, then fold it down into the lap.
                # The slack page initially preserves its angular speed and lifts outwards.
                u=(k-(3761 if idx==0 else 4278))/(1 if idx==0 else .74)
                tab=np.array([[-19,0,0,0,0,0],[-12,-1.1,1.1,-.25,-4.5,.8],[-5,-1.7,1.7,-.5,-7.2,2.2],[3,2.6,2.2,1.3,11.2,-2.9],[7,4.4,1.8,1.8,15.7,-3.4],[13,3.1,1.,.7,8.,-2.6],[22,.6,.4,-.7,-2.,-1],[34,0,0,0,0,0]])
                dx,dy,dz,rx,rz=PchipInterpolator(tab[:,0],tab[:,1:],axis=0)(u.clip(-19,34)).T*turn
                move=np.stack((dx,dy,dz),1)
                dif=points(goal)[n]+move-sh[n]
                # Preserve reach without straightening the elbow.
                smax=norm(T[j-2]-M[j-2,:3,3])+norm(T[j-1]-M[j-1,:3,3])-.39
                goal[n,:3,3]=sh[n]+dif*np.minimum(1.,smax/norm(dif))[:,None]
                axisrot=SO.from_euler('xz',np.stack([rx,rz],1),degrees=True).as_matrix()
                ax=rot(old['paper'][k]).astype(float)
                goal[n,:3,:3]=(ax@axisrot@ax.swapaxes(-1,-2))@rot(goal)[n]
        targets.append((points(goal),rot(goal)))
    st=solve(r,G,targets)
    k=np.concatenate([a for a,b in ranges])
    n=k-start
    q=rots(r)
    for j in (9,16):
        for bone in [j-2,j-1,j]:
            a=q[n,bone];b=old['q'][k,bone]
            a*=np.where(np.sum(a*b,axis=1,keepdims=True)<0.,-1.,1.)
            old['q'][k,bone]=a
    for goal,base,obj,which in zip(joints,[left,right],['paper','pen'],[(2,4),(3,5)]):
        tr=goal[n]@np.linalg.inv(base[n])
        old[obj][k]=tr@old[obj][k]
        for j in which:
            old['focus'][k,j]=np.einsum('kij,kj->ki',rot(tr),old['focus'][k,j])+points(tr)
    r2,G2=one(old)
    for j,goal in zip([9,16],joints):
        diff=norm(points(coord(G2[n],j))-points(goal)[n])
        angle_=st[int(j==16),n,2]
        note('fan arm',j,'reach cm',float(diff.max()),'bend',float(angle_.max()))
        assert diff.max()<.001
    for seq,s in ranges:
        n=seq-start
        z=SO.from_matrix((r2[n,7:10]@r2[n-1,7:10].swapaxes(-2,-1)).reshape(-1,3,3)).magnitude().reshape(-1,3)
        note('fan',seq[0],seq[-1],'resample',s[0],s[-1],'degrees/f',np.degrees(z.max(axis=0)).round(2))
        P=old['paper'][seq]
        nib=(np.linalg.inv(P)@old['pen'][seq])[:,:3,3]
        note('fan pen in frame of book',np.round(nib[::8],1).tolist())
        Right,_=mesh('W.Hand.R',np.linalg.inv(P)[:,None]@G2[n],7)
        b=distbox(Right,[0.,0.,0.],[W/2,.162,H/2])
        note('hand clear of rigid book mm',10*b.min())
        assert b.min()>0.
    return old
if __name__=='__main__':
    note('begin independent fan take',os.getpid(),sys.executable)
    take=dict(np.load(outdir/'take.npz',allow_pickle=False))
    z=source_dance(take,[(3738,3794,3943,3993),(4265,4297,3944,3983)],1.)
    # Music cut: hold the consonant after a breath, then release the final two vowels.
    keys=np.array([(85.245,.13),(85.39,.072),(85.514,.141),(85.62,.487),(85.681,.215),
                   (85.794,.665),(85.952,.837),(86.152,.724),(86.243,.642),(86.412,.261),(86.55,.137)])
    ii=np.arange(5115,5194)
    z['jaw'][ii]=PchipInterpolator(keys[:,0],keys[:,1])(ii/60)
    sh=dict(np.load(outdir/'sheet.npz',allow_pickle=False))
    stats=verify(z,sh)
    digest=keep('fan',z)
    (outdir/'fan.json').write_text(json.dumps(dict(take=digest,pages=stats),ensure_ascii=False,indent=2),'utf8')
    note('fan test copy',digest)
