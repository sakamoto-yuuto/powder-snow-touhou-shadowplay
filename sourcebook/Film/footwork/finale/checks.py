"""Independent, full-frame verification through the stage's live pose and costume meshes."""
from step import *
from overlay import overlay
import narrow
from narrow import core,cast,evaluate,intersect,chunks,bounds,parts,product,C
from scipy.spatial.distance import cdist
from types import SimpleNamespace
def local_library():
    x=C.CDLL(str(HERE/'contact.dll'))
    for k in ('deform','extent','intersections'):
        f=getattr(x,k);old=getattr(narrow.check,k)
        f.argtypes=old.argtypes;f.restype=old.restype
    narrow.check=x
local_library()
def posebatch(tag):
    m=cast.feet(tag)
    src=dict(np.load(ROOT/(tag+'.npz')))
    fitted=overlay(src,tag,HERE/'candidate.npz')
    def evaluateall(d):
        keep={k:m[k] for k in ('q','loc','world')}
        try:
            for k in ('q','loc','world'):m[k]=d[k]
            seq=[cast.sing(float(t),tag) for t in times]
            sk=np.array([p.world@np.vstack([p.skin,p.mic[None]]) for p in seq])
            aux=np.array([[*p.breeze,p.jaw,p.round,p.smile] for p in seq],dtype='f4')
        finally:
            m.update(keep)
        return sk,aux
    base,orig=evaluateall(src);fit,aux=evaluateall(fitted)
    assert np.array_equal(aux,orig)
    ref=src['q'];q=fitted['q'];w=fitted['world'];l=fitted['loc']
    assert np.all(w[sl,:3,:3]==src['world'][sl,:3,:3])
    assert np.allclose(norm(q),1,atol=1e-6)
    active=[1,2,10,11,12,17,18,19,24,25]
    others=[k for k in range(58) if k not in active]
    assert np.array_equal(ref[:,others],q[:,others])
    joints=[k for k in range(59) if k not in [0,1,10,11,12,17,18,19,24,25]]
    error=abs(fit[:,joints,:3,:3]-base[:,joints,:3,:3]).max()
    # All upper-body points undergo the same translation. Mic and wrists follow the head.
    dv=fit[:,:,:3,3][:,joints]-base[:,:,:3,3][:,joints]
    relative=abs(dv-dv[:,0,None,:]).max()
    assert error<1e-5 and relative<.0005,(error,relative)
    print(tag,'upper error',error,'residual',relative)
    m=np.ascontiguousarray(fit[:,:,:3,:4],dtype='f4')
    g=rig(tag)
    result=dict(q_error=float(abs(norm(q[sl])-1).max()),upper_matrix_delta=float(error),upper_translation_residual_cm=float(relative))
    for key in ('q','loc','world'):
        a=src[key];b=fitted[key];ids=np.flatnonzero(np.any((a-b).reshape(N,-1)!=0,axis=1))
        result[key+'_changed_range']=[int(ids[0]),int(ids[-1])]
    a0=base[:,0,:3,3];a1=fit[:,0,:3,3];delta=a1-a0
    result['root_delta_peaks_cm']=abs(delta).max(0).round(4).tolist()
    result['root_max_speed_cm_s']=float(norm(np.diff(a1,axis=0)).max()*FPS)
    result['root_min_z_cm']=round(float(a1[:,2].min()),5)
    qq=q[sl].astype(float)
    av=2*np.degrees(np.arccos(np.clip(abs((qq[1:]*qq[:-1]).sum(-1))/norm(qq[1:])/norm(qq[:-1]),-1,1)))*FPS
    result['joint_max_speed_deg_s']=round(float(av.max()),4)
    shoes_z=[];pivots=[]
    centers=[]
    shoe_mesh=shoes(tag)
    for j,k in enumerate((12,19)):
        b=fit[:,k,:3,:3];h=fit[:,k,:3,3]
        v=shoe_mesh[j]['hull']+g.h[g.names[k]]
        z=b[:,2,:]@v.T+h[:,2,None]
        contact=v[z.argmin(1)];z=z.min(1)
        shoes_z.append(z)
        pivot=.5*(contact[:-1]+contact[1:])
        speed=norm((mv(np.diff(b,axis=0),pivot)+np.diff(h,axis=0))[:,:2])*FPS
        pivots.append(speed);centers.append(b@g.h[g.names[k]]+h)
    f=np.stack(shoes_z,axis=1);v=np.stack(pivots,axis=1)
    j=TIMES[tag]['j'];other=1-j
    result['highest_swing_cm']=round(float(f[:,j].max()),5)
    result['lowest_sole_cm']=round(float(f.min()),6)
    result['max_stance_floor_error_cm']=round(float(abs(f[:,other]).max()),6)
    result['base_ankle_drift_cm']=round(float(norm(centers[other]-centers[other][0]).max()),7)
    result['step_displacement_cm']=(centers[j][round(369*60)-start]-centers[j][0]).round(4).tolist()
    result['max_fixed_contact_speed_cm_s']=round(float(v[:,other].max()),6)
    for eps in (.01,.05,.25):
        mask=(f[:-1]<eps)&(f[1:]<eps)
        p=np.unravel_index(np.argmax(mask*v),v.shape)
        result[str(eps)+'cm_peak_cm_s']=round(float(v[mask].max()),5)
        print(tag,'support',eps,v[p],times[p[0]],p[1],f[p[0]:p[0]+2,p[1]])
    # Exact horizontal separation of the rigid court shoe hulls on a fixed transverse axis.
    end=[]
    for i,k in enumerate((12,19)):
        vtx=shoe_mesh[i]['hull']+g.h[g.names[k]]
        x=fit[:,k,0,:3]@vtx.T+fit[:,k,0,3,None]
        end.append(x.min(1) if i==0 else x.max(1))
    result['min_shoe_horizontal_gap_cm']=round(float(min(end[0]-end[1])),4)
    print(tag,result)
    log(f'{tag} 完整站唱回读，抬步 {result["highest_swing_cm"]}cm，支撑踝漂移 {result["base_ankle_drift_cm"]}cm，世界上身转轴最大变化 {error:.3g}。')
    return (m,aux),result
def validate():
    log(f'PID {os.getpid()} python checks.py > checks.log，CPU 2，原 sing 和局部改步共1996个演员帧。')
    report=dict(start=start,stop=stop,timings=TIMES,hashes={str(p.relative_to(ROOT.parent)).replace(chr(92),"/"):digest(p) for p in [ROOT/'Y.npz',ROOT/'R.npz',ROOT.parent/'look'/'cast.py',ROOT.parent/'look'/'mesh.vert']})
    snap={}
    for k in 'YR':
        snap[k],report[k]=posebatch(k)
    np.savez_compressed(HERE/'poses.npz',**{k+str(j):v for k,x in snap.items() for j,v in enumerate(x)})
    mesh={k:dict(chunks(k)) for k in 'YR'}
    # Inflate face displacement for the new mesh.vert jaw curve.
    D={}
    for k in 'YR':
        for name,a in mesh[k].items():
            D[k+name]=bounds(a,*snap[k])
            if name=='face':
                D[k+name][:,0]-=1.1
                D[k+name][:,1]+=1.1
    tests=[('Y',x,'R',y) for x,y in product(parts,repeat=2)]
    tests.extend([(tag,'hand.L',tag,y) for tag in 'YR' for y in ['face','hair','torso','skirt','mic','arm.R','hand.R']])
    tests.extend([(tag,'arm.L',tag,y) for tag in 'YR' for y in ['hand.R','mic','arm.R']])
    tests.extend([(tag,'skirt',tag,y) for tag in 'YR' for y in ['mic','hand.R']])
    todo={};hits={};narrowphase=0
    for x,a,y,b in tests:
        A=D[x+a];B=D[y+b]
        gap=np.maximum(A[:,0]-B[:,1],B[:,0]-A[:,1]).max(1)
        for i in np.flatnonzero(gap<.01):todo.setdefault(i,[]).append((x,a,y,b))
    for j,rows in todo.items():
        cache={}
        def get(tag,name):
            if (tag,name) not in cache:
                sk,u=snap[tag]
                cache[tag,name]=evaluate(mesh[tag][name],sk[j],u[j])
            return cache[tag,name]
        for x,a,y,b in rows:
            gap,c,lim=intersect(get(x,a),get(y,b))
            if gap<=0:narrowphase+=1
            if c:hits.setdefault(x+a+'/'+y+b,[]).append([float(times[j]),int(c),lim.tolist()])
    report['geometry']=dict(frames=len(times),pairs=len(tests),total=len(times)*len(tests),full_mesh=sum(map(len,todo.values())),triangles=narrowphase,hits=hits)
    report['sha256']=digest(HERE/'candidate.npz')
    (HERE/'checks.json').write_text(json.dumps(report,indent=1))
    log(f'完成 {len(times)*len(tests)} 组同台/自身检验，{narrowphase} 组进入三角交叉计算，交线 {list(hits)}。')
if __name__=='__main__':validate()
