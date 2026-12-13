"""Compare the held frames with the second cut and check the replacement contract."""
from stride import *
from clearance import log
import json,hashlib
from pathlib import Path

def loadpkg(k):
    return read("medallion/acting/"+k+".npz")
q1,q2=loadpkg("Q"),loadpkg("Q2")
def metrics(q):
    hidden=(T>=413.26)&(T<=416.8)
    receive=(T>=433.37)&(T<=433.73)
    hold=(T>=433.37)&(T<=434.41)
    b=poseq(q,'B')
    g=poseq(q,'G')
    def both(fn):
        return [round(float(fn(t)),3) for s,t in sides]
    return dict(
        b_wrist_max_43337_to_43373_deg=both(lambda t:norm(rotvec(b['hand'+t][receive])).max()),
        b_wrist_max_43337_to_43441_deg=both(lambda t:norm(rotvec(b['hand'+t][hold])).max()),
        b_wrist_at_43355_deg=both(lambda t:norm(rotvec(b['hand'+t][round((433.55-406)*60)]))),
        b_kinematic_elbow_flexion_at_43340_deg=both(lambda t:np.degrees(np.arccos(np.clip(dot(unit(b.p('forearm'+t)-b.p('upper_arm'+t)),unit(b.p('hand'+t)-b.p('forearm'+t)))[round((433.4-406)*60)],-1,1)))),
        g_wrist_median_deg=both(lambda t:np.median(norm(rotvec(g['hand'+t][hidden])))),
        g_elbow_z_median_cm=both(lambda t:np.median((g.p('forearm'+t)-g.loc)[hidden,2])),
        g_wrist_x_median_cm=both(lambda t:np.median((g.p('hand'+t)-g.loc)[hidden,0])),
        g_medal_x_median_cm=round(float(np.median((q['medal'][:,:3,3]-g.loc)[hidden,0])),3))
result={k:metrics(q) for k,q in [('Q1',q1),('Q2',q2)]}
assert list(q1)==list(q2)==list(old)
for k in q2:
    assert q1[k].shape==q2[k].shape and q1[k].dtype==q2[k].dtype and np.isfinite(q2[k]).all()
    if k in ['medal','cord','cord_verts']:
        assert np.array_equal(q1[k][T>=425.4],q2[k][T>=425.4])
    elif k in ['g','b']:
        assert np.array_equal(q1[k][:,np.r_[0:6,10:13,17:27]],q2[k][:,np.r_[0:6,10:13,17:27]])
        unchanged=(T>=425.75) if k=='g' else (T<432.25)|(T>435.50)
        assert np.array_equal(q1[k][unchanged],q2[k][unchanged])
    else:
        assert np.array_equal(q1[k],q2[k])
assert max(result['Q2']['b_wrist_max_43337_to_43441_deg'])<46.
assert max(result['Q2']['g_elbow_z_median_cm'])<min(result['Q1']['g_elbow_z_median_cm'])-2.
audit=json.loads((here/'Q2-audit.json').read_text('utf8'))
sha=hashlib.sha256((here/'Q2.npz').read_bytes()).hexdigest()
assert audit['sha256']==sha
assert audit['strap']['release_frame']==26552
gap=min(m['child_hands_between_cm'] for m in audit['samples'].values() if m['child_hands_between_cm'] is not None)
assert gap>.65
result.update(validated_fields=list(q2),sha256=sha,min_between_cm=gap)
for k in 'BG':
    dat=np.loadtxt(here/('Q2-'+k+'-room.tsv'))
    assert np.max(dat[:,2::2])==0
    clothes=np.loadtxt(here/(k+'-clear.tsv'))
    assert np.max(clothes[:,[2,3,4,6]])==0
    result[k+'_arm_samples']=len(dat)
    result[k+'_garment_samples']=len(clothes)
out=here/'Q2-evidence.json'
out.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
log(f"{out} 验证通过，S2 腕峰 {result['Q2']['b_wrist_max_43337_to_43441_deg']}，四手最近间距 {gap:.3f}cm。")
print(json.dumps(result,indent=2))
