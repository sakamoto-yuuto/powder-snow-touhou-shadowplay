"""Check production compatibility and record like-for-like angles from two takes."""
from stride import *
import json,hashlib

new=read('medallion/acting/Q.npz')
assert list(new)==list(old)
for key in new:
    a,b=new[key],old[key]
    assert a.shape==b.shape and a.dtype==b.dtype and np.isfinite(a).all()
for key in ('times','start_frame','release_frame','fps','cord_tris'):
    assert np.array_equal(new[key],old[key])
out={}
def seconds(s):
    return np.round((s-406.)*60.).astype(int)
def metrics(q):
    b,g=[poseq(q,r) for r in 'BG']
    def wrist(a,start,end):
        sub=(T>=start)&(T<end)
        return np.array([np.median(norm(rotvec(a['hand'+t][sub]))) for _,t in sides]).round(2).tolist()
    def delta(a,names,start,end):
        sub=(T[:-1]>=start)&(T[1:]<end)
        return float(max(norm(rotvec(tr(a[n][:-1][sub])@a[n][1:][sub])).max() for n in names).round(2))
    def amplitude(a,rng,start,end):
        sub=(T>=start)&(T<end)
        m=a.q[sub][:,rng]
        d=norm(rotvec(tr(m[0])@m))
        return np.round(d.max(axis=0),4).tolist()
    trace={str(t):g.loc[seconds(t)].round(2).astype(float).tolist() for t in [406,409.95,413.3,416.8,418,419.5,435.35,436.4,437.9]}
    release=26552-24360
    return dict(g_walk_wrist_LR_deg=wrist(g,413.266666,419.5),
                g_present_wrist_LR_deg=wrist(g,427.8,434.39),
                b_read_wrist_LR_deg=wrist(b,434.66,440.69),
                g_max_shin_deg_per_frame=delta(g,['shin.R','shin.L'],413.26,438.),
                b_peak_forearm_deg_per_frame=delta(b,['forearm.R'],441.5,442.7),
                b_hair_20_23_from_start_deg=amplitude(b,range(20,24),406,442.7),
                g_hair_20_23_and_skirt_24_25_from_start_deg=amplitude(g,range(20,26),406,438.),
                b_wait_fingers_deg=amplitude(b,[43,46,49,52,55],406.,420.5),
                g_root_cm={t:[round(a,2) for a in q] for t,q in trace.items()},
                release_xyz_cm=q['medal'][release,:3,3].astype(float).round(3).tolist())
for name,q in [('Q0',old),('Q1',new)]:
    out[name]=metrics(q)
assert max(out['Q1']['b_read_wrist_LR_deg'])<20
assert max(out['Q1']['g_present_wrist_LR_deg'])<30
assert out['Q1']['g_max_shin_deg_per_frame']<out['Q0']['g_max_shin_deg_per_frame']
assert min(out['Q1']['b_hair_20_23_from_start_deg'])>1.
out['validated_fields']=list(old)
out['sha256']=hashlib.sha256((here/'Q.npz').read_bytes()).hexdigest()
(here/'evidence.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
print(out)
