from body import *
import ctypes as C
clip=slice(ind(411.0),ind(420.175)+1)
moving=slice(ind(413.35),ind(419.02)+1)
steady=slice(ind(414.33),ind(417.42)+1)
def solved(m):
    a=calc(m);inv=np.linalg.inv(a.R[a.parent]);a.rel=inv@a.R;a.delta=mv(inv,a.H-a.H[a.parent]);a.solve()
    R=a.world@np.linalg.inv(a.R)
    h=a.pos-mv(R,a.H)
    a.skinmat=np.ascontiguousarray(np.concatenate([R,h[...,None]],axis=-1),dtype='f4')
    a.ankle=a.pos[:,[12,19]]
    a.knee=np.rad2deg(np.arccos(np.clip(dot(a.world[:,[10,17]][:,:,:,1],a.world[:,[11,18]][:,:,:,1]),-1.,1.)))
    return a
def feet(a):
    floor=np.zeros((N,2));slip=np.zeros((N,2));pitch=np.zeros((N,2));heel=floor.copy();toe=floor.copy()
    for j,b in enumerate([12,19]):
        p=surface(j).hull
        rot=a.skinmat[:,b,:,:3].astype(float)
        Z=rot[:,2]@p.T+a.ankle[:,j,2,None]
        heel[:,j]=Z[:,p[:,1]>1.].min(axis=1)
        toe[:,j]=Z[:,p[:,1]<-9.].min(axis=1)
        floor[:,j]=Z.min(axis=1)
        r=np.diff(rot,axis=0)
        contact=p[(Z[1:]+Z[:-1]).argmin(axis=1)]
        xy=np.diff(a.ankle[:,j],axis=0)+mv(r,contact)
        slip[1:,j]=norm(xy[:,:2])*60.
        pitch[:,j]=np.rad2deg(np.arctan2(rot[:,2,1],rot[:,2,2]))
    a.floor,a.slip,a.pitch,a.heel,a.toe=floor,slip,pitch,heel,toe
    use=((floor[1:]<.06)&(floor[:-1]<.06))
    for name,s in [('steady',steady),('moving',moving),('full',clip)]:
        touching=slip[1:][s][use[s]]
        idx=np.where(use[s],slip[1:][s],0.).argmax()//2
        vel=norm(np.diff(a.loc[s],axis=0))*60.
        k=a.knee[s];w=np.abs(np.diff(k,axis=0)*60)
        z=a.loc[s,2]
        print(name,'root',np.round([vel.min(),vel.max(),z.min(),z.max()],3),'shoe floor',np.round([floor[s].min(),floor[s].max(),floor[s].min(1).max()],5),
            'slip cm/s',np.round(np.percentile(touching,[50,95,99,100]),4),T[s][idx].round(4),
            'knee range',np.round([k.min(),k.max(),w.max()],2),'dk',round(np.max(abs(np.diff(w,axis=0))),3))
    for e in stations():
        sl=slice(ind(e.start),ind(e.land)+1);j=e.j
        f=floor[sl,j];k=a.knee[sl,j];v=np.gradient(a.ankle[sl,j,0])*-60.
        print(e.i,'k',np.round(k).astype(int).tolist(),'vMax',v.max().round(2),'h',f.max().round(2))
def parts(test):
    d=geo()
    tri=np.concatenate([d['tris'][slice(*d['tri_offsets'][i:i+2])] for i,name in enumerate(d['mesh_names']) if test(name[4:])])
    verts,tris=np.unique(tri,return_inverse=True)
    verts=verts.astype('i4')
    pos=np.ascontiguousarray(d['verts'][verts],dtype='f4')
    ids=np.ascontiguousarray(d['ids'][verts],dtype='u2')
    w=np.ascontiguousarray(d['weights'][verts],dtype='f4')
    tag=np.zeros(len(pos),dtype='i4')
    out=np.zeros_like(pos)
    return SimpleNamespace(V=pos,idx=ids,w=w,tag=tag,out=out,tris=np.ascontiguousarray(tris.reshape(-1,3),dtype='u4'))
dll=C.CDLL(str(film/'footwork'/'finale'/'contact.dll'));ptr=C.c_void_p
dll.deform.argtypes=[C.c_int,*([ptr]*4),C.c_float,ptr,ptr,ptr];dll.deform.restype=None
dll.intersections.argtypes=[ptr,ptr,C.c_int,ptr,ptr,C.c_int,ptr];dll.intersections.restype=C.c_int
def deform(p,skin):
    aux=np.zeros(7,'f4')
    dll.deform(len(p.out),p.V.ctypes.data,p.idx.ctypes.data,p.w.ctypes.data,p.tag.ctypes.data,0.,skin.ctypes.data,aux.ctypes.data,p.out.ctypes.data)
    p.lo=p.out.min(0);p.hi=p.out.max(0)
def cross(a,b):
    lim=np.ascontiguousarray([np.maximum(a.lo,b.lo),np.minimum(a.hi,b.hi)],'f4')
    if (lim[0]>lim[1]).any():return 0,None
    v=dll.intersections(a.out.ctypes.data,a.tris.ctypes.data,len(a.tris),b.out.ctypes.data,b.tris.ctypes.data,len(b.tris),lim.ctypes.data)
    if not v:return 0,None
    return v,lim
def check(a,tag):
    groups=[parts(lambda n:n.endswith('.'+side) and n.startswith(('Legs','Socks','Slip-on'))) for side in 'LR']
    groups+= [parts(lambda n:n.startswith(('Dress · gathered','Dress · turned')))]
    groups+= [parts(lambda n:n.startswith('Hand.'+side+'.Skin')) for side in 'LR']
    tests=[(0,1),(0,2),(1,2),(2,3),(2,4)]
    records=[]
    for i in range(clip.start,clip.stop):
        for g in groups:deform(g,a.skinmat[i])
        for j,k in tests:
            value,lim=cross(groups[j],groups[k])
            if value:
                records.append([T[i],j,k,value,*lim.flatten()])
    a.intersections=np.array(records).reshape(-1,10)
    np.savetxt(here/(tag+'-mesh.tsv'),a.intersections,header='t\ta\tb\tcrossings\tlow_x\tlow_y\tlow_z\thigh_x\thigh_y\thigh_z',delimiter='\t',fmt='%.5f')
    for j,k in tests:
        sel=a.intersections[(a.intersections[:,1]==j)&(a.intersections[:,2]==k)]
        if len(sel):
            print('cross',j,k,len(sel),sel[0,0].round(4),sel[-1,0].round(4),sel[sel[:,3].argmax()].round(3))
        else:print('cross',j,k,0)
def labels(a,tag):
    path=here/(tag+'-trajectory.npz')
    np.savez_compressed(path,time_s=T[clip],root_cm=a.loc[clip],pelvis_cm=a.pos[clip,1],knees_cm=a.pos[clip][:,[11,18]],ankles_cm=a.ankle[clip],
        knee_deg=a.knee[clip],floor_cm=a.floor[clip],heel_cm=a.heel[clip],toe_cm=a.toe[clip],pitch_deg=a.pitch[clip],contact_cm_s=a.slip[clip])
    table=np.column_stack((T[clip],a.loc[clip],a.ankle[clip].reshape(len(T[clip]),-1),a.knee[clip],a.floor[clip],a.pitch[clip]))
    np.savetxt(here/(tag+'-trajectory.tsv'),table,fmt='%.5f',delimiter='\t',header='s\trootX\trootY\trootZ\tLx\tLy\tLz\tRx\tRy\tRz\tKneeL\tKneeR\tSoleL\tSoleR\tPitchL\tPitchR')
def main():
    tag=sys.argv[1];log(f'本机 PID {os.getpid()} python -B {" ".join(sys.argv)}，CPU 单线程 FK、鞋底、逐帧交线。')
    path=home/'acting'/(tag+'.npz')
    m=dict(np.load(path))
    if '--legs' in sys.argv:
        lower=Path(sys.argv[sys.argv.index('--legs')+1]);d=dict(np.load(lower))
        m['g'][:,bones]=d['g'][:,bones];m['g_loc']=d['g_loc'];tag+='-'+lower.stem
    a=solved(m);feet(a)
    if '--quick' not in sys.argv:check(a,tag)
    labels(a,tag)
    log(f'PID {os.getpid()} 结束。{tag}-trajectory.npz/.tsv 写入。下一步审查指标。')
if __name__=='__main__':main()
