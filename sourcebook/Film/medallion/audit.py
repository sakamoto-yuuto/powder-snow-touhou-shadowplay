"""Independent checks against production Pose and actual shoe / finger geometry."""
import sys,json,hashlib
from fk import *
sys.path.insert(0,str(base/'look'))
import core
from passage import knots
from grip import diskdist
from scipy.spatial import cKDTree
def meshindex(r,name,d):
    i=list(d['mesh_names']).index(r+' · '+name)
    return slice(*d['vert_offsets'][i:i+2])
def poseq(q,r):
    a=Rig(r);a.q=mat(q[r.lower()]);a.loc=q[r.lower()+'_loc'];a.solve()
    a.approx=a.pos.copy()
    inv=np.linalg.inv(a.R[a.parent])
    a.rel=inv@a.R
    a.delta=mv(inv,a.H-a.H[a.parent])
    a.solve()
    return a
def contacts(b):
    feet=[]
    d=read('summer/'+b.r+'.npz')
    for s,t in sides:
        v=d['verts'][meshindex(b.r,'Slip-on · sole'+t,d)]
        j=b.index['foot'+t]
        H=b.p('foot'+t)
        A=b.w('foot'+t)@np.linalg.inv(b.R[j])
        low=[];step=[]
        P=v.astype(float)-b.H[j]
        for start in range(0,N-1,120):
            end=min(start+121,N)
            p=P@tr(A[start:end])+H[start:end,None,:]
            z=p[:,:,2]
            low.append(z[:-1].min(axis=1))
            u=.5*(z[:-1]+z[1:]);w=np.exp((u.min(axis=1)[:,None]-u)/.14)
            step.append((w[:,:,None]*np.diff(p,axis=0)).sum(axis=1)/w.sum(axis=1)[:,None])
        feet.append((np.r_[np.concatenate(low),z[-1].min()],np.concatenate(step)))
    height=np.stack([p for p,_ in feet],1)
    dt=np.stack([p for _,p in feet],1)
    gap=height-height.min(1)[:,None]
    err=norm(dt[:,:,:2])*60
    moving=(norm(np.diff(b.loc,axis=0))>.008)
    slip=err[(gap[1:]<.25)&(gap[:-1]<.25)&moving[:,None]]
    return {'frames':len(slip),'p95_slip_cm_s':float(np.percentile(slip,95)),'max_slip_cm_s':float(slip.max()),'max_sole_z_cm':float(abs(height.min(axis=1)).max())}
def handcloud(pose,tag,step=18):
    d=read('summer/'+pose.who+'.npz')
    sub=meshindex(pose.who,'Hand.'+tag+'.Skin',d)
    v=d['verts'][sub][::step]
    ids=d['ids'][sub][::step]
    weights=d['weights'][sub][::step]
    transforms=pose.skin[ids]
    return (weights[:,:,None]*(mv(transforms[:,:,:3,:3],v[:,None])+transforms[:,:,:3,3])).sum(axis=1)
def main(file):
    path=home/file
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    q=read('medallion/'+file)
    summary={'file':file,'sha256':digest,'fps':60,'frames':N}
    assert all(np.isfinite(a).all() for a in q.values())
    assert all(q[k].dtype==np.float32 for k in ('g','b','g_loc','b_loc','medal','cord','cord_verts'))
    assert np.allclose(q['times'],T)
    frames=np.arange(0,N,32)
    landmarks=np.array([406.,410.6,413.27,416.8,419.,426.25,427.87,429.74,431.52,432.92,433.88,433.96,434.15,434.33,434.46,435.06,436.13,438.,440.,441.52,442.37,442.43,442.5,442.533,442.55])
    probes=np.unique(np.r_[frames,np.rint((landmarks-406)*60).astype(int)])
    actors={}
    for r in 'BG':
        bn=r.lower()
        assert q[bn].shape==(N,58,4) and q[bn+'_loc'].shape==(N,3)
        b=actors[r]=poseq(q,r)
        diff=[]
        for j in probes:
            pose=core.Pose(r,q[bn][j],b.loc[j])
            heads=mv(pose.skin[:,:3,:3],b.H)+pose.skin[:,:3,3]
            diff.append(norm(b.pos[j]-heads).max())
        assert max(diff)<.00025,max(diff)
        stats=contacts(b)
        stats.update(max_solver_approximation_cm=float(norm(b.approx-b.pos).max()),max_fk_error_cm=float(max(diff)),frames_checked=len(probes),max_quat_error=float(abs(norm(q[bn])-1.).max()),
                     max_step_deg=float(norm(rotvec(tr(b.q[1:])@b.q[:-1])).max()))
        print(r,stats)
        assert stats['max_sole_z_cm']<.0003
        assert stats['p95_slip_cm_s']<.05
        summary[r]=stats
    M=q['medal'];R=M[:,:3,:3];p=M[:,:3,3]
    assert np.allclose(np.linalg.det(R),1.,atol=1e-5)
    mount=read('props/medal.npz')['loop_mounts']
    ends=mount@tr(R)+p[:,None]
    cord=q['cord']
    length=norm(np.diff(cord,axis=1)).sum(1)
    release=int(q['release_frame']-q['start_frame'])
    assert release==2192
    pin=knots(actors['B'])
    sub=slice(2110,release+1)
    net={'max_mount_error_cm':float(norm(cord[:,[0,-1]]-ends).max()),
        'min_length_cm':float(length.min()),'max_length_cm':float(length.max()),
        'max_web_error_cm':float(norm((cord[:,32]-pin)[sub]).max()),
        'separation_one_frame_cm':float(norm((cord[:,32]-pin)[release+1])),
        'release_frame':int(q['release_frame'])}
    assert net['max_web_error_cm']<.0001
    assert net['max_length_cm']-net['min_length_cm']<.02
    assert net['separation_one_frame_cm']>5.
    print('strap',net)
    summary['strap']=net
    gaps={}
    for t in (427.99,429.81,431.47,432.18,433.87,433.98,434.13,434.28,434.41,435.68,438.03,440.35):
        i=round((t-406)*60)
        vault=[]
        for r in ('G' if t<433.75 else 'BG' if t<434.43 else 'B'):
            pose=core.Pose(r,q[r.lower()][i],q[r.lower()+'_loc'][i])
            for tag in 'LR':
                v=(handcloud(pose,tag,1)-p[i])@R[i]
                vault.append(v)
        distances=[float(diskdist(v).min()) for v in vault]
        clearance=None
        if len(vault)==4:
            left=np.vstack(vault[:2]);right=np.vstack(vault[2:])
            clearance=float(cKDTree(left).query(right,distance_upper_bound=2)[0].min())
            if not np.isfinite(clearance):clearance='> 2'
        gaps[str(t)]={'hand_rim_cm':distances,'child_hands_between_cm':clearance}
        print(t,np.round(distances,3),clearance)
    summary['samples']=gaps
    # Geometric lettering visibility from straight on. Test against the true thumb and finger silhouette.
    m=read('props/medal.npz')
    ink=m['verts'][m['part']==1][:,[0,2]]
    ink_gaps=[]
    for j in range(round((431.45-406)*60),round((433.175-406)*60),4):
        pose=core.Pose('G',q['g'][j],q['g_loc'][j])
        pts=(np.vstack([handcloud(pose,t,9) for t in 'LR'])-p[j])@R[j]
        dist=cKDTree(ink).query(pts[:,[0,2]])[0].min()
        ink_gaps.append(dist)
    print('min writing clearance',min(ink_gaps))
    summary['min_grip_to_ink_projected_cm']=float(min(ink_gaps))
    assert min(ink_gaps)>1
    (home/('verification.json' if file=='Q.npz' else 'measure.json')).write_text(json.dumps(summary,indent=2),encoding='utf8')
if __name__=='__main__':main(sys.argv[1])
