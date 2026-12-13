"""Check each invariant of the forearm-only pass."""
from stride import *
import json,hashlib
from clearance import log

q2=read("medallion/acting/Q2.npz")
q3=read("medallion/acting/Q3.npz")
assert list(q3)==list(old)
for k in q3:
    assert q3[k].dtype==old[k].dtype and q3[k].shape==old[k].shape and np.isfinite(q3[k]).all()
    if k not in ['b','g']:assert np.array_equal(q2[k],q3[k])
out=dict(sha256=hashlib.sha256((here/'Q3.npz').read_bytes()).hexdigest())
for r in 'BG':
    body=np.setdiff1d(np.arange(58),[7,8,9,14,15,16])
    assert np.array_equal(q3[r.lower()][:,body],q2[r.lower()][:,body])
    assert np.min(dot(q3[r.lower()][1:],q3[r.lower()][:-1]))>.97
    a=poseq(q3,r);b=poseq(q2,r)
    sub=(T>=433.73) if r=='B' else T>=406.
    stats={}
    for s,t in sides:
        hand='hand'+t
        p=norm(a.p(hand)[sub]-b.p(hand)[sub]).max()
        angle=norm(rotvec(tr(a.w(hand)[sub])@b.w(hand)[sub])).max()
        assert p<.00005 and angle<.00005
        stats[t]=dict(wrist_error_cm=p,orientation_error_deg=angle,
            wrist_peak_deg=float(norm(rotvec(a[hand][(T>=433.37)&(T<=433.73)])).max()))
    out[r]=stats
audit=json.loads((here/'Q3-audit.json').read_text('utf8'))
assert audit['sha256']==out['sha256']
assert audit['strap']['release_frame']==26552
gap=min(m['child_hands_between_cm'] for m in audit['samples'].values() if m['child_hands_between_cm'] is not None)
assert gap>.65
out['four_hand_gap_cm']=gap
mesh=json.loads((here/'Q3-all-arm-mesh.json').read_text('utf8'))
assert mesh['source']=='Q3.npz'
for r in 'BG':
    assert mesh[r]['n']>1900 and not mesh[r]['crossings']
out['arm_mesh']=mesh
path=here/'Q3-evidence.json'
path.write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
log(f"{path} 通过，手臂三角面和稳定抓握比对完成。")
print(out)
