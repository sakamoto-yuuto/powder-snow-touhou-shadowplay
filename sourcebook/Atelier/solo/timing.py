"""Dense test of basis continuity independent of output frame rate."""
from pathlib import Path
import sys,time
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from quality import *

start=time.perf_counter()
arm,obs,mic=create(False)
root=mic[0]
dg=bpy.context.evaluated_depsgraph_get()
prop=[Mesh(o,dg) for o in mic[1:]]
cross={o.key:o.selfpairs() for o in prop}
say('prop self intersections',cross)
duration=8.
steps=480
keys=[];heads=[];right=[];shaft=[];lengths=[]
for k in range(steps+1):
    t=k/steps
    solo.perform(arm,t)
    pb=arm.pose.bones
    keys.append(np.array([list(b.rotation_quaternion) for b in pb]))
    heads.append(list(root.matrix_world@Vector((0,0,7.87))))
    shaft.append(list(root.matrix_world.translation))
    right.append(list(pb['hand.R' if ROLE=='Y' else 'hand.L'].head))
    lengths.append([(pb[b].tail-pb[b].head).length for b in ('upper_arm'+SUFFIX,'forearm'+SUFFIX,'hand'+SUFFIX)])
    if not k%120:say('pose',k,round(time.perf_counter()-start,2))
keys=np.array(keys)
keys/=np.maximum(np.linalg.norm(keys,axis=2,keepdims=True),1.e-10)
dots=(keys[1:]*keys[:-1]).sum(2)
angles=np.degrees(2.*np.arccos(np.clip(dots,-1.,1.)))
heads=np.array(heads)
shaft=np.array(shaft)
speed=np.linalg.norm(np.diff(heads,axis=0),axis=1)*steps/duration
hold=heads[192:289]
summary=dict(role=ROLE,steps=steps+1,seconds=round(time.perf_counter()-start,2),sample_duration=duration,
             worst_consecutive_quaternion_dot=float(dots.min()),
             max_step_degrees=float(angles.max()),
             max_step_name=arm.pose.bones[int(angles.max(0).argmax())].name,
             peak_head_speed_cm_per_s=float(speed.max()),
             hold_peak_speed_cm_per_s=float(speed[192:288].max()),
             hold_head_range_mm=(np.ptp(hold,axis=0)*10).tolist(),
             mic_axis_range_cm=np.ptp(np.linalg.norm(shaft-heads,axis=1)).item(),
             bone_length_range_cm=np.ptp(lengths,axis=0).tolist(),
             frame_loop_error=float(np.max(np.abs(keys[-1]-keys[0]))),
             selfcross=cross)
say(summary)
(here/(tag+'.json')).write_text(json.dumps(dict(summary=summary,heads=heads.tolist(),
            grip=shaft.tolist(),other_wrist=right),indent=1),encoding='utf8')
assert not any(cross.values()) and dots.min()>.999 and np.ptp(lengths,axis=0).max()<.0001 and summary['frame_loop_error']<1.e-6
