"""Prove Q4 timing, handover invariants, counter-swing and triangle checks."""
from stride import *
from clearance import log
import json,hashlib,os

q3=read('medallion/acting/Q3.npz')
q4=read('medallion/acting/Q4.npz')
walk=read('medallion/footlight/walk2.npz')
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def read_json(name):return json.loads((here/name).read_text('utf8'))
def evidence():
    assert list(q4)==list(q3)==list(old)
    unchanged=(T>=432.2)&(T<=434.8)
    for k in q4:
        a,b=q3[k],q4[k]
        assert a.dtype==b.dtype==old[k].dtype and a.shape==b.shape==old[k].shape
        assert np.isfinite(b).all()
        if k in ('medal','cord','cord_verts'):
            assert np.array_equal(a[T>=426.90],b[T>=426.90])
        elif k=='g':
            x=((T>=427.18)&(T<435.02))|(T>=439.42)
            assert np.array_equal(a[x],b[x])
        elif k=='g_loc':
            assert np.array_equal(a[T>420.8],b[T>420.8])
        else:assert np.array_equal(a,b)
        if b.ndim and len(b)==N:
            assert np.array_equal(a[unchanged],b[unchanged])
    assert int(q4['start_frame'])==24360 and int(q4['release_frame'])==26552
    bones=np.r_[0,1,10,11,12,17,18,19]
    assert np.array_equal(q4['g'][:,bones],walk['g'][:,bones])
    assert np.array_equal(q4['g_loc'],walk['g_loc'])
    out=dict(sha256=digest(here/'Q4.npz'),base_sha256=digest(here/'Q3.npz'),
        walk_sha256=digest(here.parent/'footlight'/'walk2.npz'),
        fields=len(q4),unchanged_exchange_frames=int(unchanged.sum()),boy_all_frames_unchanged=True,
        prop_unchanged_from_s=426.90,unchanged_girl_s=[427.18,435.02])
    for k in 'bg':
        q=q4[k]
        m=float(dot(q[1:],q[:-1]).min())
        assert m>.97
        out[k+'_min_adjacent_dot']=m
    def phase(q):
        a=poseq(q,'G')
        f=-(a.w('pelvis')@a.R[1].T)[:,:,1].copy()
        f[:,2]=0
        f=unit(f)
        step=dot(a.p('foot.L')-a.p('foot.R'),f)
        wrist=[dot(a.p('hand'+t)-a.p('upper_arm'+t),f) for _,t in sides]
        h=a.p('head')-a.p('pelvis')
        chest=a.p('chest')-a.p('pelvis')
        slope=dot(a.p('forearm.R')-a.p('upper_arm.R'),Z)
        out={}
        for lo,hi in [(413.60,416.76),(416.76,418.90),(435.41,436.45),(436.45,437.96)]:
            use=(T>=lo)&(T<=hi)
            row={}
            for sign,side,v in zip([1,-1],'LR',wrist):
                x=sign*step[use];y=v[use]
                row[side]=dict(opposition=float(np.corrcoef(x,y)[0,1]),travel_cm=float(np.ptp(y)),
                  strong_same_direction_frames=int(((x*y>0)&(abs(x)>10)&(abs(y)>7)).sum()))
            row['head_z_range_cm']=float(np.ptp(h[use,2]))
            row['chest_x_range_cm']=float(np.ptp(chest[use,0]))
            row['right_shoulder_to_elbow_z_median_cm']=float(np.median(-slope[use]))
            out[str(lo)]=row
        return out
    out.update(old_phase=phase(q3),phase=phase(q4))
    for lo,row in out['phase'].items():
        assert row['L']['opposition']<-.90
        if float(lo)>435:assert row['R']['opposition']<-.90
    print('Counter-swing',[(k,round(x['L']['opposition'],3),round(x['R']['opposition'],3)) for k,x in out['phase'].items()])
    return out

def finish(out):
    audit=read_json('Q4-audit.json')
    assert audit['sha256']==out['sha256'] and audit['strap']['release_frame']==26552
    mesh=read_json('Q4-all-arm-mesh.json')
    for r in 'BG':
        assert mesh[r]['n']>1900 and not mesh[r]['crossings']
    surface=read_json('Q4-surfaces.json')
    assert not surface['hits'] and len(surface['pairs'])==6 and surface['frames']>1450
    skirt=read_json('clearance-Q4.json')
    assert skirt['n_frames']==1633 and not skirt['intersections']
    out.update(arm_mesh=mesh,surfaces=surface,leg_skirt_frames=skirt['n_frames'],girl=audit['G'],strap=audit['strap'])
    path=here/'Q4-evidence.json'
    path.write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
    log(f"PID {os.getpid()} {path} 完成，兼容性、交牌、步态相位、前臂、指裙、奖牌、动态带检查通过。")
    print(path,out['sha256'])
if __name__=='__main__':
    log(f"PID {os.getpid()} 本机 {sys.executable} {' '.join(sys.argv)} 检查 Q4 交接与步态。")
    out=evidence()
    if 'quick' not in sys.argv:finish(out)
    else:print(out)
