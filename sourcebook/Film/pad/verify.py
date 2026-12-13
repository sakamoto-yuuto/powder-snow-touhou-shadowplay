"""Round-trip hand, rig, trajectory, camera and expressive movement checks."""
import sys,hashlib,json
sys.dont_write_bytecode=True
from check import *
from cameras import camera_args
sys.path.insert(0,str(HERE.parent/'look'))
from core import Pose,framecam
def asdict(times,dist):
    return dict(time=times,span=float(np.ptp(dist)),lo=float(np.min(dist)),hi=float(np.max(dist)))
def verify():
    assert Q['q'].shape==(27072,58,4) and Q['q'].dtype==np.float32
    assert Q['loc'].shape==(27072,3) and np.max(abs(Q['loc'][:,:2]))==0
    assert np.max(abs(norm(Q['q'])-1))<1e-5
    assert all(np.isfinite(value).all() for value in Q.values() if value.dtype.kind=='f')
    assert np.allclose(Q['q'][:,0],[1,0,0,0])
    report={}
    for key in ['paper','pen']:
        d=dict(np.load(HERE/(key+'.npz')))
        assert d['tris'].dtype==np.uint32 and d['verts'].dtype==np.float32
        assert d['part'].dtype==np.int32 and d['value'].dtype==np.float32
        assert d['tris'].max()<len(d['verts'])
        for f in ('part','value'):
            a=d[f][d['tris']]
            assert np.all(a[:,0:1]==a)
        m=Q[key]
        assert m.shape==(27072,4,4) and m.dtype==np.float32
        assert np.max(np.abs(np.linalg.det(m[:,:3,:3])-1))<1e-5
        assert np.all(m[:,3]==np.array([0,0,0,1]))
        r=Rot.from_matrix(m[start:end+1,:3,:3])
        ang=np.degrees((r[:-1].inv()*r[1:]).magnitude())
        report[key]={'vertices':len(d['verts']),'triangles':len(d['tris']),'max_deg_per_frame':float(ang.max())}
        if key=='paper':
            for k in (1,2):
                use=Q['sheet']==k
                stroke=d[f'stroke{k}']
                assert np.min(np.diff(Q['write'][use]))>=-1e-6
                assert np.min(np.diff(Q['ink_end'][use]))>=0
                assert np.all(Q['ink_first'][use]==int(stroke[0,1]))
                assert Q['ink_end'][use].max()==int(stroke[-1,1])
                assert Q['ink_end'][use].max()<=len(d['tris'])
                report['paper'][f'strokes{k}']=int(stroke[-1,-1])+1
    for side,k in [('L',9),('R',16)]:
        got=xform(G[:,k]@M[k],edge if k==9 else nib_local)
        want=xform(page,pinch) if k==9 else pen[:,:3,3]
        held=(t>56.32)&(t<72.97)
        distance=norm(got-want)[held]
        assert distance.max()<.0001
        report['grasp_'+side+'_max_cm']=float(distance.max())
    nib_err=np.abs((v@pen)[Q['drawing'][start:end+1],1,3]+.194)
    assert nib_err.max()<.0001
    report['nib_motion_plane_max_cm']=float(nib_err.max())
    report['ink_clearance_cm']=.007
    report['drawing_frames']=len(nib_err)
    motion={}
    mouth=xform(G[:,5],[0,-8.2,143.35])
    ML=xform(G[:,9],T[9]);MR=xform(G[:,16],T[16])
    for tag,a,b in [('calm',37.2,46.49),('call',46.49,55.19),('tensed',76.65,81.95),('big',81.95,84.99),('recover',85.55,90.62)]:
        ok=(t>=a)&(t<b)
        motion[tag]=dict(t=[a,b],mouth_dz_cm=float(np.ptp(mouth[ok,2])),
            peak_mouth_speed_cm_s=float(norm(np.diff(mouth[ok],axis=0)).max()*60),
            mean_mouth_speed_cm_s=float(norm(np.diff(mouth[ok],axis=0)).mean()*60),
            peak_jaw=float(Q['jaw'][start:end+1][ok].max()),
            hand_path_cm=[float(norm(np.diff(m[ok],axis=0)).sum()) for m in [ML,MR]])
    report['motion']=motion
    F=Q['source_time'][round(264.63*60):round(269.9*60)]
    assert len(F)==316 and np.all(np.diff(F)>=0)
    assert np.array_equal(Q['q'][np.rint(F*60).astype('i4')],Q['q'][round(264.63*60):round(269.9*60)])
    report['recall']=[len(F),float(F.min()),float(F.max())]
    sample=np.arange(0,N,17)
    maxskin=0
    for i in sample:
        p=Pose('W',q[i],Q['loc'][start+i])
        maxskin=max(maxskin,float(np.abs(p.skin-G[i]).max()))
        assert np.isfinite(framecam(*camera_args(Q,start+i,p.world))).all()
    assert maxskin<1e-4
    report['parent_skin_matrix_max']=maxskin
    report['camera_pose_checks']=len(sample)
    delta=2*np.degrees(np.arccos(np.clip(abs((q[:-1]*q[1:]).sum(-1)),0,1)))
    report['peak_joint_deg_frame']=float(delta.max())
    assert delta.max()<10
    report['files']={k:hashlib.sha256((HERE/k).read_bytes()).hexdigest() for k in ['Q.npz','paper.npz','pen.npz','ward.mp4','shots.png']}
    (HERE/'verification.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print(json.dumps(report,indent=2))
if __name__=='__main__':verify()
