"""Explore a narrow, reachable set of white octaves with both pad envelopes supported."""
from rubato import *
from scipy.spatial import ConvexHull
rng=np.random.default_rng(857)
def try_pose():
    n=44000
    X,Y,Z,U,V,W,A,B,y1,y2=(rng.uniform(l,h,n) for l,h in
    [(5.1,5.94),(2.68,3.88),(76.22,76.85),(31.,39.),(4.6,8.2),(-2.,3.),
     (-.84,-.27),(16.31,16.99),(-1.30,-.61),(-2.46,-.78)])
    D=rz(U)@rx(V)@ry(W)
    window=(1,2,3,4)
    vec=p[np.arange(27,42,3)]-p[9]
    palm=basis(-ey,-ex)@basis(vec[1:].mean(axis=0),vec[1]-vec[4]).T
    mid=np.column_stack([X,Y,Z])[:,None]+mat((D@palm)[:,None],vec)
    end=np.stack([np.column_stack([A,y1,72.927-.049*y1]),np.column_stack([B,y2,72.89-.049*y2])],axis=1)
    G=end-mid[:,[0,4]]
    reach=norm(G)
    avail=np.flatnonzero((reach[:,0]<7.18)&(reach[:,1]<5.80)&(mid[:,:,2].min(axis=1)>75.35))
    print('reachable',len(avail))
    if not len(avail):return
    x=np.stack([X,Y,Z,U,V,W,A,B,y1,y2],axis=1)[avail]
    g=G[avail];D=D[avail];end=end[avail]
    score=.009*(np.maximum(0,x[:,3]-31.))+.18*np.maximum(0,76.54-x[:,2])
    for i,(j,f) in enumerate([(0,27),(4,39)]):
        u=g[:,i];n=unit(u);r=book.rig
        a,b,c=norm((tail-p)[f:f+3])
        length=norm(u);under=np.sqrt(np.maximum(0,a+b+c-length))
        d0=np.minimum(31 if j else 18,22*under)
        distal=np.deg2rad(np.minimum([32.,46.][i],under*[37.,41.][i]))
        bc=np.sqrt(b*b+c*c+2*b*c*np.cos(distal))
        bb=np.arccos(np.clip((length**2+bc**2-a*a)/(2*length*bc),-1,1))
        cc=np.arcsin(c*np.sin(distal)/bc)
        pole=np.array([0.,-.96,.68]) if j else np.array([-.68,-.18,.91])
        arc=unit(pole-n*dot(n,pole)[:,None])
        if j:arc=unit(np.stack([np.zeros(len(u)),n[:,2],-n[:,1]],axis=1)+.6*arc)
        off=mat(D,np.array([.54,-.56,.96]) if j else np.array([-.92,.16,.52]))
        along=unit(off-n*dot(n,off)[:,None])
        arc=unit(arc+(.27 if j else .28)*(along-arc))
        pole2=unit(ez-n*n[:,2:3])
        arc=unit(.035*arc+.965*pole2)
        angle=cc-bb-distal
        vec=n*np.cos(angle[:,None])+arc*np.sin(angle[:,None])
        M=align(mat(D@palm,axis[f+2,:,1]),vec)@D@palm
        m=r['ids'][:,0]
        sub=np.flatnonzero((m==f+2)|(m==f+1))[::3]
        pts=r['verts'][sub]
        vox=(pts-tail[f+2])@tr(M)+end[:,i,None]
        v2=n*np.cos((cc-bb)[:,None])+arc*np.sin((cc-bb)[:,None])
        M2=align(mat(D@palm,axis[f+1,:,1]),v2)@D@palm
        ph=(pts-tail[f+1])@tr(M2)+end[:,i,None]-c*vec[:,None]
        t=((r['ids'][sub]==f+2)*r['weights'][sub]).sum(axis=1)
        vox=vox*t[None,:,None]+ph*(1.-t[None,:,None])
        margin=(vox[:,:,0]-15.30) if j else (1.22-vox[:,:,0])
        mn=np.where(vox[:,:,2]<74.01,margin,8.).min(axis=1)
        score+=7.*np.maximum(0,.065-mn)-.3*np.minimum(mn,.24)
        x=np.column_stack([x,length,mn,vox[:,:,2].min(axis=1)])
    print(x[np.argsort(score)[:9]].round(3))
try_pose()
